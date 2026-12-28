from pathlib import Path
p=Path('snapshot/selfhost/native/research_field_minimal.syl')
s=p.read_text()
s=s.replace('null as **Node','null as *ZfWinner').replace('found:**Node','found:*ZfWinner')
s=s.replace('found.*=d','found.*.decl=d')
s=s.replace('let winner:*Node=null as *Node;','let winner:ZfWinner=ZfWinner{.decl=null as *Node,.ordinal=0-1};')
s=s.replace('let wp:**Node=','let wp:*ZfWinner=')
s=s.replace('(winner==decls.data[0])','(winner.decl==decls.data[0])').replace(',winner,1,',',winner.decl,1,')
assert 'found.*.decl=d' in s and '**Node' not in s
p.with_name('research_field_boxed.syl').write_text(s)
