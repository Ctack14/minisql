(* The syntax tree. The parser builds this, the executor reads it. *)
structure Syntax = 
struct 
    (* Gives a value for a row *)
    datatype operand = 
        Lit of Values.value (* Number or string from query *)
        | Col of string     (* The column name *)
    
    datatype comparison = Eq | Ne | Lt | Le | Gt | Ge

    datatype cond = 
        Cmp of comparison * operand * operand
        | And of cond * cond
        | Or of cond * cond
        | Not of cond
    
    (* The entire query. whereClause since "where" is reserved in SML. Type aliasing with `type` uses structural typing, so any
    record with exactly these 5 names automatically become a `select` without a constructor *)
    type select = {
        columns: string list option,    (* use NONE for `SELECT *` *)
        table: string,
        whereClause: cond option,
        orderBy: (string * bool) option,
        limit: int option
    }
end
