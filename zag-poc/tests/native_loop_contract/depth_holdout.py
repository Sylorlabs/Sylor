"""Add signed equality and canary oracle to unchanged upstream host test."""
import pathlib,sys
pin,out=map(pathlib.Path,sys.argv[1:])
s=(pin/'tests/gfx1010_vm.syl').read_text()
p='    let dq:Gfx1010VmQueue=gfxvm_queue_new();'
assert s.count(p)==1
extra='''
    let c2=list.make[i64](4);c2.len=4;let z2=list.make[i64](4);z2.len=4;
    c2.data[0]=1;c2.data[1]=2;c2.data[2]=1234567;c2.data[3]=7654321;
    z2.data[0]=0;z2.data[1]=0xFFFFFFFF;z2.data[2]=1234567;z2.data[3]=7654321;
    let ib2=make_depth_ib(4096,8192,12288,0xCAFE,0,2);
    let r2:Gfx1010VmResult=gfxvm_run_depth(db,ib2.data[0..ib2.len],4096,8192,12288,c2.data,z2.data,2,13);
    check("two-lane signed equality and negative depth, exact fences and guards",
          r2.ok&&r2.workgroups==2&&r2.instructions==30&&r2.stores==2&&r2.fence==13&&r2.error_code==0&&
          c2.data[0]==0xCAFE&&c2.data[1]==2&&z2.data[0]==0&&z2.data[1]==0xFFFFFFFF&&
          c2.data[2]==1234567&&c2.data[3]==7654321&&z2.data[2]==1234567&&z2.data[3]==7654321,&failures);
'''
out.write_text(s.replace(p,extra+p))
