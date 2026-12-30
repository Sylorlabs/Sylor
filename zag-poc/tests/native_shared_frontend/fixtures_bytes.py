import pathlib,sys
p=pathlib.Path(sys.argv[1])
(p/'invalid-utf8.syl').write_bytes(b'fn x()i32{return 1;}\xff')
(p/'nul.syl').write_bytes(b'fn x()i32{return 1;}\x00')
(p/'crlf.syl').write_bytes('fn main()i32{\r\n\tlet s:[]u8="λ";\r\nreturn 0;\r\n}'.encode())
