(* Contains `Values` which defines each of the four types of values that could be held by a cell. Also contains all the rules for reading and comparing them *)
structure Values = 
struct
    datatype value = INTEGER of int 
    | REAL of real
    | TEXT of string
    | NULL

    fun typeName (INTEGER _) = "INTEGER"
    | typeName (REAL _) = "REAL"
    | typeName (TEXT _) = "TEXT"
    | typeName NULL = "NULL"

    (* -------------------Regex functions for what counts as a number --------------------------*)
    fun digitsOrEmpty s = CharVector.all Char.isDigit s

    fun allDigits s = s <> "" andalso digitsOrEmpty s

    fun dropSign s = 
        if String.isPrefix "+" s orelse String.isPrefix "-" s 
        then String.extract(s, 1, NONE) 
        else s

    fun isInteger s = allDigits (dropSign s)

    fun isMantissa s = case String.fields (fn c => c = #".") s of
        [whole] => allDigits whole
        | [whole, frac] => (whole <> "" orelse frac <> "") andalso digitsOrEmpty whole andalso digitsOrEmpty frac
        | _ => false

    fun isReal s = case String.fields (fn c => c = #"e" orelse c = #"E") (dropSign s) of
        [mantissa] => isMantissa mantissa
        | [mantissa, exponent] => isMantissa mantissa andalso allDigits (dropSign exponent)
        | _ => false

    (* -------------------Converting cell values---------------------------*)
    fun toInteger "" = NULL
        | toInteger s = INTEGER (valOf (Int.fromString s))

    fun toReal "" = NULL
        | toReal s = REAL (valOf (Real.fromString s))

    fun toText "" = NULL
        | toText s = TEXT s

    (* Decide column type and call the converting function *)
    fun convertCells cells = 
        let 
            val filled = List.filter (fn x => x <> "") cells
        in    
            if null filled then toText
            else if List.all isInteger filled then toInteger
            else if List.all isReal filled then toReal
            else toText
        end

    (*--------------------Comparing cells----------------------------------*)

    fun order (NULL, _) = NONE
        | order (_, NULL) = NONE
        | order (INTEGER a, INTEGER b) = SOME (Int.compare (a, b))
        | order (INTEGER a, REAL b) = SOME (Real.compare (Real.fromInt a, b))
        | order (REAL a, INTEGER b) = SOME (Real.compare (a, Real.fromInt b))
        | order (REAL a, REAL b) = SOME (Real.compare (a, b))
        | order (TEXT a, TEXT b) = SOME (String.compare (a, b))
        | order (a, b) = raise Errors.MiniSQLError ("Cannot compare " ^ typeName a ^ " and " ^ typeName b)

    (*--------------------Printing-----------------------------------------*)
    fun minus s = String.translate (fn #"~" => "-" | c => String.str c) s

    fun show (INTEGER n) = minus (Int.toString n)
        | show (REAL r) = minus (Real.toString r)
        | show (TEXT s) = s
        | show NULL = ""
end
