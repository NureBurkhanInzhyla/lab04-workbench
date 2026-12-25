"""Перетворення схеми БД на артефакти життєвого циклу ПЗ."""

import re
from datetime import date
from pathlib import Path


def quote_identifier(name: str) -> str:
    """Екранування SQL-ідентифікаторів."""
    return '"' + name.replace('"', '""') + '"'


def to_sql(schema: dict, index_review: dict | None = None) -> str:
    """Формування DDL-файла зі схемою реляційної БД."""
    lines = []
    tables = schema.get("tables", [])

    for table in tables:
        definitions = []

        for column in table.get("columns", []):
            nullable = "" if column["nullable"] else " NOT NULL"
            definitions.append(
                f"    {quote_identifier(column['name'])} "
                f"{column['data_type']}{nullable}"
            )

        primary_key = table.get("primary_key", [])
        if primary_key:
            columns = ", ".join(
                quote_identifier(c) for c in primary_key
            )
            definitions.append(f"    PRIMARY KEY ({columns})")

        lines.append(
            f"CREATE TABLE {quote_identifier(table['name'])} (\n"
            + ",\n".join(definitions)
            + "\n);"
        )
        lines.append("")

    # Зовнішні ключі додаються після створення всіх таблиць.
    for table in tables:
        for i, fk in enumerate(table.get("foreign_keys", []), 1):
            columns = ", ".join(
                quote_identifier(c) for c in fk["columns"]
            )
            referenced_columns = ", ".join(
                quote_identifier(c) for c in fk["referenced_columns"]
            )
            constraint = quote_identifier(f"fk_{table['name']}_{i}")

            lines.append(
                f"ALTER TABLE {quote_identifier(table['name'])} "
                f"ADD CONSTRAINT {constraint} "
                f"FOREIGN KEY ({columns}) "
                f"REFERENCES {quote_identifier(fk['referenced_table'])} "
                f"({referenced_columns});"
            )

    for i, index in enumerate(
        (index_review or {}).get("recommendations", []), 1
    ):
        columns = ", ".join(
            quote_identifier(c) for c in index["columns"]
        )
        index_name = quote_identifier(f"idx_{index['table']}_{i}")
        lines.append(
            f"CREATE INDEX {index_name} "
            f"ON {quote_identifier(index['table'])} ({columns});"
        )

    return "\n".join(lines).rstrip() + "\n"


def to_mermaid(schema: dict) -> str:
    """Формування ER-діаграми у форматі Mermaid."""
    lines = ["erDiagram"]

    for table in schema.get("tables", []):
        lines.append(f"    {table['name']} {{")

        primary_key = table.get("primary_key", [])
        foreign_columns = {
            column
            for fk in table.get("foreign_keys", [])
            for column in fk["columns"]
        }

        for column in table.get("columns", []):
            keys = []

            if column["name"] in primary_key:
                keys.append("PK")

            if column["name"] in foreign_columns:
                keys.append("FK")

            key_mark = f" {','.join(keys)}" if keys else ""

            data_type = re.sub(
                r"[^a-zA-Z0-9_]", "_", column["data_type"]
            )

            lines.append(
                f"        {data_type} {column['name']}{key_mark}"
            )

        lines.append("    }")

    for table in schema.get("tables", []):
        nullable = {
            column["name"]: column["nullable"]
            for column in table.get("columns", [])
        }

        for fk in table.get("foreign_keys", []):
            optional = any(
                nullable.get(column, False)
                for column in fk["columns"]
            )
            parent = "|o" if optional else "||"
            child = (
                "|o"
                if set(fk["columns"]) == set(table["primary_key"])
                else "o{"
            )
            lines.append(
                f"    {fk['referenced_table']} {parent}--{child} "
                f'{table["name"]} : "references"'
            )

    return "\n".join(lines) + "\n"


def slugify(title: str) -> str:
    """Безпечне ім'я файла."""
    cleaned = re.sub(
        r"[^\w\s-]", "", title, flags=re.UNICODE
    ).strip()
    return re.sub(r"\s+", " ", cleaned)[:80] or "database-schema"


def to_vault_note(
    schema: dict, report: str, run_id: str, reviewer: str
) -> str:
    tags = "[database-schema, generated, approved]"

    return (
        f"---\ntags: {tags}\n"
        f'source: "workbench run {run_id}"\n'
        f"approved_by: {reviewer!r}\n"
        f"updated: {date.today().isoformat()}\n---\n"
        f"{report}\n"
    )


def save_to_vault(
    vault: Path, note_text: str,
    title: str, folder: str = "Inbox",
) -> Path:
    """Збереження нотатки без перезапису наявних файлів."""
    target_dir = (vault / folder).resolve()

    if not target_dir.is_relative_to(vault.resolve()):
        raise ValueError("folder outside the vault")

    target_dir.mkdir(parents=True, exist_ok=True)

    base = slugify(title)
    path, n = target_dir / f"{base}.md", 2

    while path.exists():
        path, n = target_dir / f"{base} ({n}).md", n + 1

    path.write_text(note_text, encoding="utf-8")
    return path