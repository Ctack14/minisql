"""
The Lexer! Turns a query's text into a list of tokens.

It reads through a query character by character and groups them into tokens (keywords, numbers, names, strings, and
symbols). It passes tokens off to the parser, so that the parser doesn't have to worry about single characters and can
just handle whole words.

No grammar enforcing happens here, that's the responsibility of the parser
"""

import string
from dataclasses import dataclass
from enum import Enum, auto

from minisql.errors import error_at


class TokenType(Enum):
    """Every kind of token possible"""

    # Keywords
    SELECT = auto()
    FROM = auto()
    WHERE = auto()
    AND = auto()
    OR = auto()
    NOT = auto()
    ORDER = auto()
    BY = auto()
    ASC = auto()
    DESC = auto()
    LIMIT = auto()

    # Names and literals
    IDENTIFIER = auto()
    NUMBER = auto()
    STRING = auto()

    # Comparisons
    EQ = auto()
    NE = auto()
    LT = auto()
    LE = auto()
    GT = auto()
    GE = auto()

    # Arithmetic
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()

    # Punctuation
    COMMA = auto()
    LPAREN = auto()
    RPAREN = auto()
    SEMICOLON = auto()

    # Marker for the end of the query; the parser can look for this and not worry about reading past list end.
    EOF = auto()


@dataclass
class Token:
    """One token from the query."""

    # What type of token it is
    kind: TokenType
    # The value, varies by type
    value: object
    # Index where the token starts.
    position: int

# Keywords listed explicitly; using TokenType[word.upper()] would accept "eof" as a keyword.
_KEYWORDS = {kind.name: kind for kind in (
    TokenType.SELECT,
    TokenType.FROM,
    TokenType.WHERE,
    TokenType.AND,
    TokenType.OR,
    TokenType.NOT,
    TokenType.ORDER,
    TokenType.BY,
    TokenType.ASC,
    TokenType.DESC,
    TokenType.LIMIT,
    )}

# Check the two-character symbols first so "<=" doesn't become LT EQ.
_TWO_CHAR_SYMBOLS = {
    "!=": TokenType.NE,
    "<>": TokenType.NE, # SQL uses this
    "<=": TokenType.LE,
    ">=": TokenType.GE,
}

_ONE_CHAR_SYMBOLS = {
    "=": TokenType.EQ,
    "<": TokenType.LT,
    ">": TokenType.GT,
    "+": TokenType.PLUS,
    "-": TokenType.MINUS,
    "*": TokenType.STAR,
    "/": TokenType.SLASH,
    ",": TokenType.COMMA,
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    ";": TokenType.SEMICOLON,
}

# Restrict to ASCII only so characters from other alphabets aren't accepted
_DIGITS = set(string.digits)
_NAME_START = set(string.ascii_letters + "_")
_NAME_CHARS = _NAME_START | _DIGITS


def tokenize(query):
    """
    Take a query string and split it into a list of `Token`s.

    Always ends with an EOF token. If text is invalid (can't turn into a token), raise `MiniSQLError`.
    Keywords are case-insensitive.
    """
    return _Lexer(query).run()

class _Lexer:
    """
    Iterates through the query and groups characters into tokens as it goes.

    Using a class here allows shared reading position and token list.
    """

    def __init__(self, query):
        self.query = query
        self.pos = 0
        self.tokens = []

    def run(self):
        """Take the whole query and return the tokens."""

        while self.pos < len(self.query):
            char = self.query[self.pos]
            # Tokens types are decided by the first character. _read_ methods move self.pos past the token read.
            if char.isspace():
                self.pos += 1
            elif char in _NAME_START:
                self._read_word()
            elif char in _DIGITS or (char == "." and self._peek(1) in _DIGITS):
                self._read_number()
            elif char == "'":
                self._read_quoted("'", TokenType.STRING)
            elif char == '"':
                self._read_quoted('"', TokenType.IDENTIFIER)
            else:
                self._read_symbol()
        self.tokens.append(Token(TokenType.EOF, None, self.pos))
        return self.tokens

    def _peek(self, offset=0):
        """
        Returns the character at the offset after the current character. Checks use sets since "" in "+-" evaluates
        to True.
        """

        index = self.pos + offset
        return self.query[index] if index < len(self.query) else ""

    def _skip_digits(self):
        while self._peek() in _DIGITS:
            self.pos += 1

    def _read_word(self):
        """Handles reading keywords and names."""

        start = self.pos
        while self._peek() in _NAME_CHARS:
            self.pos += 1
        word = self.query[start:self.pos]
        kind = _KEYWORDS.get(word.upper(), TokenType.IDENTIFIER)
        self.tokens.append(Token(kind, word, start))

    def _read_number(self):
        """Handles reading number literals. Unsigned, since signs will be interpreted as a separate token
        (e.g. `-5` -> MINUS and then NUMBER)."""

        start = self.pos
        is_real = False
        self._skip_digits()
        if self._peek() == ".":
            is_real = True
            self.pos += 1
            self._skip_digits()
        if self._peek() in {"e", "E"}:
            is_real = True
            self.pos += 1
            if self._peek() in {"+", "-"}:
                self.pos += 1
            if self._peek() not in _DIGITS:
                raise error_at(self.query, start, "malformed number")
            self._skip_digits()
        if self._peek() in _NAME_CHARS or self._peek() == ".":
            raise error_at(self.query, start, "malformed number")

        text = self.query[start:self.pos]
        value = float(text) if is_real else int(text)
        self.tokens.append(Token(TokenType.NUMBER, value, start))

    def _read_quoted(self, quote, kind):
        """Read text contained in a quotation.

        Single quotes (e.g. 'gin') is a STRING value. Double quotes are a name. two single quotes become one (e.g.
        'it''s' -> it's).
        """

        start = self.pos
        self.pos += 1 # step past opening quote
        pieces = []
        while True:
            char = self._peek()
            if char == "":
                what = "string" if kind is TokenType.STRING else "quoted name"
                raise error_at(self.query, start, f"unterminated {what}")
            self.pos += 1
            if char != quote:
                pieces.append(char)
            elif self._peek() == quote:
                pieces.append(quote)    # keep one quote, continue
                self.pos += 1
            else:
                break                   # closing quote

        # Collect all the pieces and join them outside the loop so we don't build a new string each time
        value = "".join(pieces)
        if kind is TokenType.IDENTIFIER and value == "":
            raise error_at(self.query, start, "empty quoted name")
        self.tokens.append(Token(kind, value, start))

    def _read_symbol(self):
        """Handles reading punctuation and operators. Tries the Two-Character ones first"""

        # Python allows us to slice past the end of a string
        two = self.query[self.pos:self.pos + 2]
        if two in _TWO_CHAR_SYMBOLS:
            kind, text = _TWO_CHAR_SYMBOLS[two], two
        elif self._peek() in _ONE_CHAR_SYMBOLS:
            kind, text = _ONE_CHAR_SYMBOLS[self._peek()], self._peek()
        else:
            raise error_at(self.query, self.pos, f"unexpected character {self._peek()!r}")
        self.tokens.append(Token(kind, text, self.pos))
        self.pos += len(text)