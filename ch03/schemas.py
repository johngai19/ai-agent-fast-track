"""第 3 章结构化抽取实战：简历与发票两套 JSON Schema。

Schema 本身就是正文讨论的对象，字段与约束的取舍见第 3 章 3.3 节。
只用 JSON Schema 的常用子集（type / properties / required / items /
pattern / format 之外不用冷门关键字），保证主流校验器与各家模型的
结构化输出实现都能覆盖。
"""

RESUME_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string", "description": "姓名"},
        "phone": {
            "type": ["string", "null"],
            "pattern": "^[0-9\\- ]{7,20}$",
            "description": "本人手机号，原文没有则为 null",
        },
        "email": {
            "type": ["string", "null"],
            "pattern": "^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$",
            "description": "邮箱，原文没有则为 null",
        },
        "years_experience": {
            "type": "number",
            "minimum": 0,
            "description": "工作年限，数字（年），如 7 或 5.5",
        },
        "current_title": {"type": "string", "description": "最近一份工作的职位"},
        "skills": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 1,
            "description": "技能清单，逐项拆开，不要整段照抄",
        },
        "education": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "school": {"type": "string"},
                    "major": {"type": "string"},
                    "degree": {"type": "string", "description": "如 本科 / 硕士"},
                    "graduation_year": {"type": "integer"},
                },
                "required": ["school", "degree", "graduation_year"],
            },
        },
        "work_history": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "company": {"type": "string"},
                    "title": {"type": "string"},
                    "start": {
                        "type": "string",
                        "pattern": "^\\d{4}-\\d{2}$",
                        "description": "入职年月，YYYY-MM",
                    },
                    "end": {
                        "type": ["string", "null"],
                        "pattern": "^\\d{4}-\\d{2}$",
                        "description": "离职年月，YYYY-MM；在职为 null",
                    },
                },
                "required": ["company", "title", "start", "end"],
            },
            "minItems": 1,
        },
    },
    "required": [
        "name", "phone", "email", "years_experience",
        "current_title", "skills", "education", "work_history",
    ],
    "additionalProperties": False,
}

INVOICE_SCHEMA = {
    "type": "object",
    "properties": {
        "invoice_code": {"type": "string", "pattern": "^\\d{12}$"},
        "invoice_number": {"type": "string", "pattern": "^\\d{8}$"},
        "issue_date": {
            "type": "string",
            "pattern": "^\\d{4}-\\d{2}-\\d{2}$",
            "description": "开票日期，YYYY-MM-DD",
        },
        "seller": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "tax_id": {"type": "string", "pattern": "^[0-9A-Z]{18}$"},
            },
            "required": ["name", "tax_id"],
        },
        "buyer": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "tax_id": {"type": "string", "pattern": "^[0-9A-Z]{18}$"},
            },
            "required": ["name", "tax_id"],
        },
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "quantity": {"type": "number"},
                    "unit_price": {"type": "number"},
                    "amount": {"type": "number"},
                },
                "required": ["name", "quantity", "unit_price", "amount"],
            },
            "minItems": 1,
        },
        "subtotal": {"type": "number", "description": "不含税合计"},
        "tax_rate": {"type": "number", "description": "税率，如 0.06"},
        "tax_amount": {"type": "number"},
        "total_with_tax": {"type": "number", "description": "价税合计"},
        "currency": {"type": "string", "enum": ["CNY"]},
    },
    "required": [
        "invoice_code", "invoice_number", "issue_date", "seller", "buyer",
        "items", "subtotal", "tax_rate", "tax_amount", "total_with_tax",
        "currency",
    ],
    "additionalProperties": False,
}

SCHEMAS = {"resume": RESUME_SCHEMA, "invoice": INVOICE_SCHEMA}
