"""
The parser itself. It takes a list of tokens and turns it into a syntax tree.

The parser is responsible for enforcing the grammar of a query. It makes sure the tokens are in an order that MiniSQL
can understand by building a `minisql.syntax.Select`.
It only checks shape, the executor will compare it to the actual data to see if it makes sense.
"""
__all__ = ["_Parser", "parse"]

from minisql.errors import error_at
from minisql.lexer import TokenType
from minisql.syntax import Binary, Column, Literal, OrderBy, Select, Unary

# Maps the operator tokens to the text stored in the tree
_COMPARISONS = {
    TokenType.EQ: "=",
    TokenType.NE: "!=",
    TokenType.LT: "<",
    TokenType.GT: ">",
    TokenType.LE: "<=",
    TokenType.GE: ">=",
}

_SUM_OPERATORS = {
    TokenType.PLUS: "+",
    TokenType.MINUS: "-"}
_PRODUCT_OPERATORS = {
    TokenType.STAR: "*",
    TokenType.SLASH: "/",
}

def parse(tokens, query):
    """
    Take the output from the lexer and build a syntax tree from it.

    `query` is just used to point to the issue in error messages, the tree is created from tokens alone.
    """

    return _Parser(tokens, query).run()

class _Parser:
    """
    Contains one method per grammar rule. The token list and position are shared by all methods; a class allows this to
    be easily shared and not passed around.
    """

    def __init__(self, tokens, query):
        self.tokens = tokens
        self.query = query
        self.position = 0

    def run(self):
        """Initiate parsing the query. Checks to make sure the entire query is handled."""

        select = self._query()
        self._match(TokenType.SEMICOLON)
        if not self._at(TokenType.EOF):
            raise self._expected("end of query")
        return select

# ----------------------------------------------------------------------------------------------------------------------
    def _query(self):
        """
        Takes the tokens and breaks them up by `WHERE`, `ORDER BY`, and `LIMIT`.
        """
        self._expect(TokenType.SELECT, "SELECT")
        columns = self._columns()
        self._expect(TokenType.FROM, "FROM")
        table = self._expect(TokenType.IDENTIFIER, "Table name")

        # Clauses only need to look ahead one token since they start with their own keyword.
        # Order matters: WHERE, ORDER BY, then LIMIT

        where = None
        if self._match(TokenType.WHERE):
            where = self._expr()

        order_by = None
        if self._match(TokenType.ORDER):
            self._expect(TokenType.BY, "BY after ORDER")
            name = self._expect(TokenType.IDENTIFIER, "Name")
            descending = False
            if self._match(TokenType.DESC):
                descending = True
            else:
                self._match(TokenType.ASC) # Default, but if included it must be consumed
            order_by = OrderBy(Column(name.value, name.position), descending)

        limit = None
        if self._match(TokenType.LIMIT):
            limit = self._limit()

        return Select(columns, table.value, table.position, where, order_by, limit)

    def _columns(self):
        """
        Handles column selection, checks for `*`,
        """
        # Check `*` first, if it's right after SELECT, it means all columns, otherwise its multiplication.
        if self._match(TokenType.STAR):
            return None     # Meaning every column
        columns = [self._expr()]
        while self._match(TokenType.COMMA):
            columns.append(self._expr())
        return columns

    def _limit(self):
        """A whole number that comes after LIMIT"""

        token = self._expect(TokenType.NUMBER, "whole number after LIMIT")
        if not isinstance(token.value, int):
            raise error_at(self.query, token.position, "LIMIT needs a whole number")
        return token.value

    def _expr(self):
        """
        Entry point to check expressions, ordered by the loosest bindings first

        expr = and_expr {OR and_expr}
        """

        left = self._and_expr()
        # OR groups to the left, so a loop is used instead of recursion
        while self._match(TokenType.OR):
            left = Binary("OR", left, self._and_expr())
        return left

    def _and_expr(self):
        """
        and_expr = not_expr {AND not_expr}
        """
        left = self._not_expr()
        while self._match(TokenType.AND):
            left = Binary("AND", left, self._not_expr())
        return left

    def _not_expr(self):
        """
        not_expr = NOT not_expr | comparison
        """

        if self._match(TokenType.NOT):
            return Unary("NOT", self._not_expr())
        return self._comparison()

    def _comparison(self):
        """
        comparison = sum [(= | != | < | <= | > | >=) sum]
        """

        left = self._sum()
        op_token = self._peek()
        if op_token.kind not in _COMPARISONS:
            return left
        self._advance()
        right = self._sum()
        # if is used to block chained comparison operators.
        if self._peek().kind in _COMPARISONS:
            raise self._error("use AND instead of chaining comparisons")
        return Binary(_COMPARISONS[op_token.kind], left, right)

    def _sum(self):
        """
        sum = product {(+ | -) product}
        """

        left = self._product()
        while self._peek().kind in _SUM_OPERATORS:
            op = _SUM_OPERATORS[self._advance().kind]
            left = Binary(op, left, self._product())
        return left

    def _product(self):
        """
        product = unary {(* | /) unary}
        """

        left = self._unary()
        while self._peek().kind in _PRODUCT_OPERATORS:
            op = _PRODUCT_OPERATORS[self._advance().kind]
            left = Binary(op, left, self._unary())
        return left

    def _unary(self):
        """
        unary = - unary | primary
        -5 -> MINUS then NUMBER
        """
        if self._match(TokenType.MINUS):
            return Unary("-", self._unary())
        return self._primary()

    def _primary(self):
        """
        primary = number | string | name | ( expr )
        """
        token = self._peek()
        if token.kind in (TokenType.NUMBER, TokenType.STRING):
            self._advance()
            return Literal(token.value)
        if token.kind is TokenType.IDENTIFIER:
            self._advance()
            return Column(token.value, token.position)
        if self._match(TokenType.LPAREN):
            inner = self._expr()
            self._expect(TokenType.RPAREN, "')'")
            return inner
        raise self._expected("value, column name, or '('")

# ----------- Moving through tokens ------------------------------------------------------------------------------------

    def _peek(self):
        """Current token, doesn't move past it."""

        return self.tokens[self.position]

    def _advance(self):
        """Move past current token and return it. Stop at EOF"""
        token = self.tokens[self.position]
        if token.kind is not TokenType.EOF:
            self.position += 1
        return token

    def _at(self, kind):
        """True if current token is `kind`"""

        return self._peek().kind is kind

    def _match(self, kind):
        """Moves past and returns the token if the type is `kind`, otherwise returns None and stays put."""
        if self._at(kind):
            return self._advance()
        return None

    def _expect(self, kind, what):
        """A non-optional `_match`. `what` refers to the token in the error message"""
        token = self._match(kind)
        if token is None:
            raise self._expected(what)
        return token

    def _error(self, message):
        """An error to point at the current token."""

        return error_at(self.query, self._peek().position, message)

    def _expected(self, what):
        """
        'expected X but found Y' for the current token.
        """
        return self._error(f"expected {what} but found {_describe(self._peek())}")

def _describe(token):
    """Helper to name tokens in error messaging."""
    if token.kind is TokenType.EOF:
        return "end of query"
    if token.kind is TokenType.STRING:
        return f"string {token.value!r}"
    return f"'{token.value}'"