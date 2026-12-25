"""Контракти даних між агентами: кожен агент повертає JSON за схемою."""
 
from typing import Literal
 
from pydantic import BaseModel, Field
 
 
class Column(BaseModel):
    name: str = Field(description="Column name")
    data_type: str = Field(description="SQL data type")
    nullable: bool = Field(description="Whether NULL is allowed")


class ForeignKey(BaseModel):
    columns: list[str] = Field(description="Local column names")
    referenced_table: str = Field(description="Referenced table name")
    referenced_columns: list[str] = Field(
        description="Referenced column names in the same order")


class Table(BaseModel):
    name: str = Field(description="Table name")
    columns: list[Column] = Field(description="Table columns")
    primary_key: list[str] = Field(
        description="Columns of the primary key")
    foreign_keys: list[ForeignKey] = Field(
        description="Foreign key references; empty if none")


class DatabaseSchema(BaseModel):
    title: str = Field(description="Short database schema title")
    tables: list[Table] = Field(description="Relational tables")
    assumptions: list[str] = Field(
        description="Assumptions and open questions")


class NormalizationReview(BaseModel):
    normal_form: str = Field(
        description="Highest normal form supported by the schema")
    issues: list[str] = Field(
        description="Normalization violations and anomalies")
    recommendations: list[str] = Field(
        description="Specific changes to improve normalization")


class IndexRecommendation(BaseModel):
    table: str = Field(description="Table to index")
    columns: list[str] = Field(description="Ordered index columns")
    reason: str = Field(description="Reason for the proposed index")


class IndexReview(BaseModel):
    recommendations: list[IndexRecommendation] = Field(
        description="Recommended indexes for the database schema")


class Verdict(BaseModel):
    decision: Literal["APPROVE", "REVISE"] = Field(
        description="Accept the schema or request revision")
    comments: list[str] = Field(
        description="Specific changes the data modeler must make")