"""Детерміновані вузли графа: перевірки і маршрутизація без LLM."""
 
import re
 
from google.adk import Context, Event
 
MAX_DRAFTS = 3         
MAX_REQUEST_CHARS = 2000
 
def as_text(node_input) -> str:
    """Перше повідомлення графа надходить як types.Content, а не рядок."""
    if hasattr(node_input, "parts"):
        return "".join(p.text or "" for p in node_input.parts or [])
    return str(node_input or "")
 
 
def intake(ctx: Context, node_input) -> Event:
    """Перевіряє запит користувача і готує стан."""
    text = as_text(node_input).strip()
    ctx.state["drafts"] = 0
    ctx.state["feedback"] = ""
    ctx.state["format_issues"] = []

    if len(text) < 15:
        return Event(
            route="reject",
            output="Опишіть вимоги до БД щонайменше одним реченням."
        )

    if len(text) > MAX_REQUEST_CHARS:
        return Event(
            route="reject",
            output=f"Запит довший за {MAX_REQUEST_CHARS} символів; скоротіть його."
        )

    ctx.state["request"] = text
    return Event(route="ok", output=text)
 
 
def format_issues(db_schema: dict) -> list[str]:
    """Формальні вимоги до схеми БД, які перевіряє код, а не модель."""
    issues = []
    tables = db_schema.get("tables") or []
    table_names = {table.get("name") for table in tables}

    if not tables:
        issues.append("Схема БД не містить таблиць.")

    for table in tables:
        name = table.get("name", "")

        if not table.get("primary_key"):
            issues.append(f"Таблиця {name} не має первинного ключа.")

        for fk in table.get("foreign_keys") or []:
            target = fk.get("referenced_table")

            if target not in table_names:
                issues.append(
                    f"Зовнішній ключ таблиці {name} "
                    f"посилається на неіснуючу таблицю {target}."
                )

    return issues
 
 
def format_check(ctx: Context, node_input) -> Event:
    """Повертає невалідну схему проєктувальнику."""
    ctx.state["drafts"] = ctx.state.get("drafts", 0) + 1
    issues = format_issues(node_input or {})

    if issues and ctx.state["drafts"] < MAX_DRAFTS:
        ctx.state["feedback"] = "Виправ схему: " + " ".join(issues)
        return Event(route="fix", output=issues)

    ctx.state["format_issues"] = issues
    return Event(route="ok", output=node_input)
 
 
def gate(ctx: Context, node_input) -> Event:
    """Рішення рецензента + ліміт ітерацій -> куди йти далі."""
    verdict = node_input or {}

    if (
        verdict.get("decision") == "APPROVE"
        and not ctx.state.get("format_issues")
    ):
        ctx.state["stop_reason"] = "approved"
        return Event(route="publish", output=verdict)

    if ctx.state.get("drafts", 0) >= MAX_DRAFTS:
        ctx.state["stop_reason"] = "max_drafts"
        return Event(route="publish", output=verdict)

    ctx.state["feedback"] = "; ".join(verdict.get("comments", []))
    return Event(route="revise", output=verdict)

 
 
def render_report(state: dict) -> str:
    """Збирає підсумковий Markdown зі стану сесії."""
    db_schema = state.get("db_schema") or {}
    normalization = state.get("normalization_review") or {}
    indexes = state.get("index_review") or {}
    verdict = state.get("verdict") or {}

    lines = [f"# {db_schema.get('title', 'Схема реляційної БД')}", "", "## Таблиці",]

    for table in db_schema.get("tables", []):
        lines += ["", f"### {table['name']}", "", "| Стовпець | Тип даних | NULL |", "|---|---|---|",]

        for column in table.get("columns", []):
            nullable = "Так" if column["nullable"] else "Ні"
            lines.append(f"| {column['name']} | {column['data_type']} | {nullable} |")

        lines.append(f"Первинний ключ: {', '.join(table.get('primary_key', []))}")

        for fk in table.get("foreign_keys", []):
            lines.append(
                f"- Зовнішній ключ: {', '.join(fk['columns'])} → "
                f"{fk['referenced_table']}"
                f"({', '.join(fk['referenced_columns'])})"
            )

    lines += [
        "",
        "## Припущення",
        *[f"- {a}" for a in db_schema.get("assumptions", [])],
        "",
        "## Нормалізація",
        f"Нормальна форма: {normalization.get('normal_form', '?')}",
        "",
        "Виявлені порушення:",
        *[f"- {i}" for i in normalization.get("issues", [])],
        "",
        "Рекомендації:",
        *[f"- {r}" for r in normalization.get("recommendations", [])],
        "",
        "## Рекомендовані індекси",
    ]

    for index in indexes.get("recommendations", []):
        lines.append(
            f"- {index['table']} ({', '.join(index['columns'])}): "
            f"{index['reason']}"
        )

    decision = verdict.get("decision", "?")
    if state.get("format_issues"):
        decision = "REVISE"

    lines += ["", "## Рішення", f"{decision} після {state.get('drafts', 0)} чернеток " f"(причина зупинки: {state.get('stop_reason', '?')}).",]

    if decision != "APPROVE" and verdict.get("comments"):
        lines += [ "", "Невиконані зауваження:", *[f"- {c}" for c in verdict["comments"]],]

    if state.get("format_issues"):
        lines += [ "", "Порушення формату:", *[f"- {i}" for i in state["format_issues"]],]

    return "\n".join(lines)
 
 
def publish(ctx: Context, node_input) -> Event:
    report = render_report(ctx.state.to_dict())
    ctx.state["report"] = report
    return Event(message=report, output=report)
 
 
def reject(ctx: Context, node_input) -> Event:
    return Event(message=f"Запит відхилено: {node_input}", output=None)

