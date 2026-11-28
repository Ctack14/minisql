(* The Lexer. It takes the query string and turns it into a list of tokens. It has the same job as lexer.py, the difference is that it grabs tokens by
pattern matching instead of keeping a position that moves through the string. *)
structure Lexer = 
struct
    datatype Token = 
        SELECT | FROM | WHERE | AND | OR | NOT | ORDER | BY | ASC | DESC | LIMIT
        | IDENT of string
        | NUMBER of Values.value
        | STRING of string
        | EQ | NE | LT | GT | LE | GE
        | STAR | COMMA | LPAREN | RPAREN | SEMICOLON
        | EOF
    
    fun keyword word = 
        case String.map Char.toUpper word of
            "SELECT" => SELECT | "FROM" => FROM | "WHERE" => WHERE | "AND" => AND | "OR" => OR | "NOT" => NOT
            | "ORDER" => ORDER | "BY" => BY | "ASC" => ASC | "DESC" => DESC | "LIMIT" => LIMIT
            | _ => IDENT word
        
    fun isWordChar c = Char.isAlphaNum c orelse c = #"_"
    fun isNumberChar c = Char.isDigit c orelse c = #"."

    (* takes a predicate p and splits a list into: the longest front section that matches p & the rest of the list. *)
    fun span p (c :: rest) =
        if p c then 
            let 
                val (front, back) = span p rest 
            in 
                (c :: front, back) 
            end
        else ([], c :: rest)
        | span _ [] = ([], [])

    fun number text = 
        if Values.isInteger text then Values.toInteger text
        else if Values.isReal text then Values.toReal text
        else raise Errors.MiniSQLError ("malformed number: '" ^ text ^ "'")
    
    (* Read within quotes. Go to the closing quote and return the text read and the chars after. A double quote stands for one quote *)
    fun readQuoted q chars = 
        let
            fun loop ([], _) = raise Errors.MiniSQLError "Unterminated String"
            | loop (c :: rest, text) = 
                if c <> q then loop (rest, c :: text)
                else case rest of
                    next :: after => if next = q then loop (after, q :: text) else (implode (rev text), rest)
                    | [] => (implode (rev text), [])
        in
            loop (chars, [])
        end
    
    (* Check two-character symbols first so that '<=' matches with LE instead of matching with LT and then EQ. *)
    fun lex ([], tokens) = rev (EOF :: tokens)
        | lex (#"!" :: #"=" :: rest, tokens) = lex (rest, NE :: tokens)
        | lex (#"<" :: #">" :: rest, tokens) = lex (rest, NE :: tokens)
        | lex (#"<" :: #"=" :: rest, tokens) = lex (rest, LE :: tokens)
        | lex (#">" :: #"=" :: rest, tokens) = lex (rest, GE :: tokens)
        | lex (#"=" :: rest, tokens) = lex (rest, EQ :: tokens)
        | lex (#"<" :: rest, tokens) = lex (rest, LT :: tokens)
        | lex (#">" :: rest, tokens) = lex (rest, GT :: tokens)
        | lex (#"*" :: rest, tokens) = lex (rest, STAR :: tokens)
        | lex (#"," :: rest, tokens) = lex (rest, COMMA :: tokens)
        | lex (#"(" :: rest, tokens) = lex (rest, LPAREN :: tokens)
        | lex (#")" :: rest, tokens) = lex (rest, RPAREN :: tokens)
        | lex (#";" :: rest, tokens) = lex (rest, SEMICOLON :: tokens)
        | lex (#"'" :: rest, tokens) = 
            let
                val (text, after) = readQuoted #"'" rest 
            in
                lex (after, STRING text :: tokens)
            end
        | lex (#"\"" :: rest, tokens) = 
            let
                val (name, after) = readQuoted #"\"" rest
            in
                lex (after, IDENT name :: tokens)
            end
        | lex (c :: rest, tokens) = 
            if Char.isSpace c then lex (rest, tokens)
            else if Char.isAlpha c orelse c = #"_" then (* Not isWordChar because that accepts digits *)
                let 
                    val (word, after) = span isWordChar (c :: rest)
                in 
                    lex (after, keyword (implode word) :: tokens) 
                end
            else if isNumberChar c then
                let 
                    val (digits, after) = span isNumberChar (c :: rest)
                in
                    lex (after, NUMBER (number (implode digits)) :: tokens)
                end
            else raise Errors.MiniSQLError ("Unexpected character: " ^ String.str c)
    
    fun tokenize query = lex (explode query, [])
end