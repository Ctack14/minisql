(* CSV Loader. Takes a folder of CSV files and loads them into the database tables. No CSV reader in SML standard library *)
structure CSVLoader =
struct
    (* The table, held in memory. Rows are vectors so that reading one at column i is one step, just like Python lists. *)
    type table = {name: string, columns: string list, rows: Values.value Vector.vector list}

    (* Uses substring until the end of trimming to avoid copying *)
    fun trim s = Substring.string (Substring.dropl Char.isSpace (Substring.dropr Char.isSpace (Substring.full s)))

    (* Splits a line into indivual cells. Cells starting with " can hold commas. "" is an escaped quote. Finished cells go on the front
    of `cells` and characters on the front of `cell`, so both are reversed after the build is finished. 
    cell: chars in the current cell (reversed)
    cells: list of cells finished so far (reversed) *)
    fun splitLine line = 
        let
            fun finish cell = implode (rev cell)
            fun plain ([], cell, cells) = rev (finish cell :: cells)
                | plain (#","::rest, cell, cells) = plain (rest, [], finish cell :: cells)
                | plain (#"\""::rest, [], cells) = quoted (rest, [], cells)
                | plain (c::rest, cell, cells) = plain (rest, c :: cell, cells)
                and quoted ([], _, _) = raise Errors.MiniSQLError "Unclosed quote in CSV line"
                | quoted (#"\"" :: #"\"" :: rest, cell, cells) = quoted (rest, #"\"" :: cell, cells)
                | quoted (#"\"" :: rest, cell, cells) = plain (rest, cell, cells)
                | quoted (c :: rest, cell, cells) = quoted (rest, c :: cell, cells)
        in
            map trim (plain (explode line, [], []))
        end
    
    fun readLines path  = 
        let
            val input = TextIO.openIn path
            fun loop lines = 
                case TextIO.inputLine input of
                    SOME line => loop (line :: lines)
                    | NONE => rev lines
                val lines = loop []
            in
                TextIO.closeIn input;
                lines
            end
    
    (* Reads a CSV file and puts it in a table, named after the file. Cells are trimmed, so blank ones come out as "" *)
    fun loadTable path = 
        let
            val file = OS.Path.file path
            val records = List.filter (fn cells => cells <> [""]) (map splitLine (readLines path))
            val (header, body) = 
                case records of
                    [] => raise Errors.MiniSQLError ("Empty CSV File at: " ^ path)
                    | first :: rest => (first, rest)
            val width = List.length header
            (* List app applies side effects only; we can use it to check row length is the same as header without making a new list *)
            val () = List.app (fn cells => if length cells <> width then raise Errors.MiniSQLError (file ^ " has a row with the wrong number of cells.") else ()) body
            fun column i = map (fn cells => List.nth (cells, i)) body
            (* Tabulate allows us to use an index to slice vertically through body. This way we can get values in a column to determine the converter we need. *)
            val converters = List.tabulate (width, fn i => Values.convertCells (column i))
            fun convertRow cells = Vector.fromList (ListPair.map (fn (convert, cell) => convert cell) (converters, cells))
        in
            {name = String.map Char.toLower (#base (OS.Path.splitBaseExt file)), columns = header, rows = map convertRow body}
        end

    (* Get each CSV file in a dir as a full path *)
    fun csvFiles dir = 
        let
            val stream = OS.FileSys.openDir dir
            fun loop files = 
                case OS.FileSys.readDir stream of
                    NONE => files
                    | SOME file =>
                        if OS.Path.ext file = SOME "csv" 
                            then loop (OS.Path.joinDirFile {dir=dir, file=file} :: files)
                            else loop files
            val files = loop []
        in
            OS.FileSys.closeDir stream;
            files
        end
        handle OS.SysErr _ => raise Errors.MiniSQLError ("Couldn't open directory: " ^ dir)
    
    fun loadTables dir = map loadTable (csvFiles dir)
end



