"""Готові відповіді агентів для тестів."""
 
REQUEST = "Спроєктуй базу даних для зберігання інформації про студентів та кафедри."
 
GOOD = {
    "title": "База даних університету",
    "tables": [
        {
            "name": "departments",
            "columns": [
                {
                    "name": "id",
                    "data_type": "INTEGER",
                    "nullable": False
                },
                {
                    "name": "name",
                    "data_type": "VARCHAR(100)",
                    "nullable": False
                },
            ],
            "primary_key": ["id"],
            "foreign_keys": [],
        },
        {
            "name": "students",
            "columns": [
                {
                    "name": "id",
                    "data_type": "INTEGER",
                    "nullable": False
                },
                {
                    "name": "name",
                    "data_type": "VARCHAR(100)",
                    "nullable": False
                },
                {
                    "name": "department_id",
                    "data_type": "INTEGER",
                    "nullable": False
                },
            ],
            "primary_key": ["id"],
            "foreign_keys": [
                {
                    "columns": ["department_id"],
                    "referenced_table": "departments",
                    "referenced_columns": ["id"],
                }
            ],
        },
    ],
    "assumptions": [
        "Кожен студент належить до однієї кафедри."
    ],
}
NORMALIZATION = {
    "normal_form": "3NF",
    "issues": [],
    "recommendations": [],
}
INDEXES = {
    "recommendations": [
        {
            "table": "students",
            "columns": ["department_id"],
            "reason": "Прискорення пошуку студентів за кафедрою.",
        }
    ]
}
APPROVE = {"decision": "APPROVE", "comments": []}

