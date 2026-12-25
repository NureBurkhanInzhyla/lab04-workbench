from tests.fixtures import GOOD, INDEXES
from workbench.exporters import to_sql, to_mermaid


def test_sql_export():
    sql = to_sql(GOOD, INDEXES)

    assert "CREATE TABLE" in sql
    assert "departments" in sql
    assert "students" in sql
    assert "PRIMARY KEY" in sql
    assert "FOREIGN KEY" in sql
    assert "CREATE INDEX" in sql


def test_mermaid_export():
    diagram = to_mermaid(GOOD)

    assert diagram.startswith("erDiagram")
    assert "departments" in diagram
    assert "students" in diagram
    assert "department_id" in diagram