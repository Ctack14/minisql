(* The exception to raise for errors in the data or in the query.*)
structure Errors = 
struct
    exception MiniSQLError of string
end