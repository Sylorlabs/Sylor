import pathlib,sys
p=pathlib.Path(sys.argv[1]);base=(p/'nested.syl').read_text()
(p/'interpolation_bulk.syl').write_text(''.join(base.replace('sample',f'sample{i}') for i in range(2000)))
(p/'late.syl').write_text(('// large ordinary prefix with f" lookalikes\n'*5000)+base)
(p/'crlf.syl').write_bytes('fn main()i32{\r\n\tlet s:[]u8="λ";\r\nreturn 0;\r\n}'.encode())
