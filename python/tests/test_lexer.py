"""Tests for taking a query and turning it into tokens."""

import pytest

from minisql.errors import MiniSQLError
from minisql.lexer import TokenType, tokenize

def kinds(query):
    """Types of tokens without EOF at end"""
    return [token.kind for token in tokenize(query)][:-1]

def values(query):
    """Values for tokens in a `query`. Without EOF at end"""
    return [token.value for token in tokenize(query)][:-1]

def test_empty_query_is_just_eof():
    tokens = tokenize("")
    assert len(tokens) == 1
    assert tokens[0].kind is TokenType.EOF

def test_full_query():
    assert kinds("SELECT name, abv FROM cocktails WHERE spirit = 'gin' ORDER BY abv DESC LIMIT 5") == [
        TokenType.SELECT, TokenType.IDENTIFIER, TokenType.COMMA, TokenType.IDENTIFIER, TokenType.FROM, TokenType.IDENTIFIER,
        TokenType.WHERE, TokenType.IDENTIFIER, TokenType.EQ, TokenType.STRING, TokenType.ORDER, TokenType.BY,
        TokenType.IDENTIFIER, TokenType.DESC, TokenType.LIMIT, TokenType.NUMBER,
    ]

def test_keywords_ignore_casing():
    assert kinds("select FROM WhErE") == [TokenType.SELECT, TokenType.FROM, TokenType.WHERE]
    assert values("select") == ["select"]