(* The Parser. It builds a syntax tree out of a list of tokens. Instead of using a position like `parser.py`, each function 
matches tokens, and returns what it parsed with the tokens remaining. This pair is passed to the next function. *)
signature PARSER =              (* Basically an interface *)
sig
    val parse : Lexer.Token list -> Syntax.select
    val parseSql : string -> Syntax.select
end

structure Parser :> PARSER =    (* Implements PARSER. Hides everything not listed in it*)
struct
    open Lexer Syntax

    (* Name the token for error messaging. It mirrors `parser.py`'s `_describe`. *)
    fun describe SELECT = "'SELECT'"
    | describe FROM = "'FROM'"
    | describe WHERE = "'WHERE'"
    | describe AND = "'AND'"
    | describe OR = "'OR'"
    | describe NOT = "'NOT'"
    | describe ORDER = "'ORDER'"
    | describe BY = "'BY'"
    | describe ASC = "'ASC'"
    | describe DESC = "'DESC'"
    | describe LIMIT = "'LIMIT'"
    | describe (IDENT name) = "'" ^ name ^ "'"
    | describe (NUMBER v) = "'" ^ Values.show v ^ "'"
    | describe (STRING s) = "string '" ^ s ^ "'"
    | describe EQ = "'='"
    | describe NE = "'!='"
    | describe LT = "'<'"
    | describe GT = "'>'"
    | describe LE = "'<='"
    | describe GE = "'>='"
    | describe STAR = "'*'"
    | describe COMMA = "','"
    | describe LPAREN = "'('"
    | describe RPAREN = "')'"
    | describe SEMICOLON = "';'"
    | describe EOF = "end of query"

    fun expected what [] = raise Errors.MiniSQLError ("expected " ^ what ^ " but found end of query.")
        | expected what (token :: _) = raise Errors.MiniSQLError ("expected " ^ what ^ " but found " ^ describe token ^ ".")
    
    fun parseNames (IDENT name :: COMMA :: rest) = 
            let
                val (names, rest') = parseNames rest        (* Saw the ' online, turns out it's valid in SML as a variable name for things just like this *)
            in
                (name :: names, rest')
            end
        | parseNames (IDENT name :: rest) = ([name], rest)
        | parseNames tokens = expected "column name" tokens
    
    fun parseColumns (STAR :: rest) = (NONE, rest)
        | parseColumns tokens = 
            let
              val (names, rest) = parseNames tokens
            in
              (SOME names, rest)        (* Using SOME matches the return type *)
            end

    (* operand = name | number | string *)
    fun parseOperand (IDENT name :: rest) = (Col name, rest)        (* column name *)
        | parseOperand (NUMBER v :: rest) = (Lit v, rest)           (* literal value *)
        | parseOperand (STRING s :: rest) = (Lit (Values.TEXT s), rest)
        | parseOperand tokens = expected "value or column name" tokens
    
    fun parseComparison (EQ :: rest) = (Eq, rest)
        | parseComparison (NE :: rest) = (Ne, rest)
        | parseComparison (LT :: rest) = (Lt, rest)
        | parseComparison (LE :: rest) = (Le, rest)
        | parseComparison (GT :: rest) = (Gt, rest)
        | parseComparison (GE :: rest) = (Ge, rest)
        | parseComparison tokens = expected "comparison (=, !=, <, <=, >, >=)" tokens

    (* The conditions. By ordering the loosest binding first they can just call each other:
        cond = andCond {OR andCond}
        andCond = notCond {AND notCond}
        notCond = NOT notCond | primary
        primary = ( cond ) | operand comparison operand 
        
        all functions are: Token list -> cond * Token list 
    *)
    fun parseOr tokens = 
        let
            fun loop (left, OR :: rest) =
                let
                    val (right, rest') = parseAnd rest
                in
                    loop (Or (left, right), rest')
                end
            | loop (left, rest) = (left, rest)
        in
            loop (parseAnd tokens)
        end

    and parseAnd tokens =
        let
            fun loop (left, AND :: rest) =
                let
                    val (right, rest') = parseNot rest
                in
                    loop (And (left, right), rest')
                end
            | loop (left, rest) = (left, rest)
        in
            loop (parseNot tokens)
        end
    
    and parseNot (NOT :: rest) = 
        let
            val (c, rest') = parseNot rest
        in
            (Not c, rest')
        end 
        | parseNot tokens = parsePrimary tokens
    
    and parsePrimary (LPAREN :: rest) = 
        (case parseOr rest of         (*Back to the top*)
            (condition, RPAREN :: rest') => (condition, rest')
            | (_, rest') => expected "')'" rest')
        | parsePrimary tokens =
            let
                val (left, rest1) = parseOperand tokens
                val (cmp, rest2) = parseComparison rest1
                val (right, rest3) = parseOperand rest2
            in
                (Cmp (cmp, left, right), rest3)
            end
    

    fun parseWhere (WHERE :: rest) =
        let
            val (c, rest') = parseOr rest
        in
            (SOME c, rest')
        end 
        | parseWhere tokens = (NONE, tokens)
    

    fun parseOrderBy (ORDER :: BY :: IDENT name :: DESC :: rest) = (SOME (name, true), rest)
        | parseOrderBy (ORDER :: BY :: IDENT name :: ASC :: rest) = (SOME (name, false), rest)
        | parseOrderBy (ORDER :: BY :: IDENT name :: rest) = (SOME (name, false), rest)      (* default ascending *)
        | parseOrderBy (ORDER :: BY :: rest) = expected "Name" rest
        | parseOrderBy (ORDER :: rest) = expected "BY after ORDER" rest
        | parseOrderBy tokens = (NONE, tokens)
    
    fun parseLimit (LIMIT :: NUMBER (Values.INTEGER n) :: rest) = (SOME n, rest)
        | parseLimit (LIMIT :: NUMBER _ :: _) = raise Errors.MiniSQLError "LIMIT needs a whole number"
        | parseLimit (LIMIT :: rest) = expected "whole number after LIMIT" rest
        | parseLimit tokens = (NONE, tokens)
    
    fun parseEnd [EOF] = ()
    | parseEnd [SEMICOLON, EOF] = ()
    | parseEnd tokens = expected "end of query" tokens


    (* Whole query:
    SELECT columns FROM table [WHERE cond] [ORDER BY name [ASC | DESC]] [LIMIT number] [;] 
    *)
    fun parse (SELECT :: rest0) =
        let
            val (columns, rest1) = parseColumns rest0
            val (table, rest2) = 
                (case rest1 of
                    FROM :: IDENT name :: rest => (name, rest)
                    | FROM :: rest => expected "Table name" rest
                    | rest => expected "FROM" rest)
            val (whereClause, rest3) = parseWhere rest2
            val (orderBy, rest4) = parseOrderBy rest3
            val (limit, rest5) = parseLimit rest4
            val () = parseEnd rest5
        in 
        (* Automatically becomes the `select` type from structural typing with type aliasing *)
            {columns = columns, table = table, whereClause = whereClause, orderBy = orderBy, limit = limit}
        end
        | parse tokens = expected "SELECT" tokens
    
    fun parseSql query = parse (tokenize query)
end