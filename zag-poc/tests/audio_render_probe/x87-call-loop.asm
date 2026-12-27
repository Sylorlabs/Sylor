    10ad:	c5 fb 11 6c 24 18    	vmovsd %xmm5,0x18(%rsp)
    10b3:	49 8d 1c 2c          	lea    (%r12,%rbp,1),%rbx
    10b7:	66 0f 1f 84 00 00 00 	nopw   0x0(%rax,%rax,1)
    10be:	00 00
    10c0:	c5 fb 11 54 24 08    	vmovsd %xmm2,0x8(%rsp)
    10c6:	c5 fb 10 0d 42 0f 00 	vmovsd 0xf42(%rip),%xmm1        # 2010 <_IO_stdin_used+0x10>
    10cd:	00
    10ce:	49 83 c7 08          	add    $0x8,%r15
    10d2:	dd 44 24 08          	fldl   0x8(%rsp)
    10d6:	c5 fb 11 54 24 10    	vmovsd %xmm2,0x10(%rsp)
    10dc:	d9 fe                	fsin
    10de:	dd 5c 24 08          	fstpl  0x8(%rsp)
    10e2:	c5 fb 10 44 24 08    	vmovsd 0x8(%rsp),%xmm0
    10e8:	e8 73 01 00 00       	call   1260 <_ZL4gaindd>
    10ed:	c5 fb 10 54 24 10    	vmovsd 0x10(%rsp),%xmm2
    10f3:	c4 c1 7b 11 47 f8    	vmovsd %xmm0,-0x8(%r15)
    10f9:	c5 eb 58 54 24 18    	vaddsd 0x18(%rsp),%xmm2,%xmm2
    10ff:	4c 39 fb             	cmp    %r15,%rbx
    1102:	75 bc                	jne    10c0 <main+0x70>
    1104:	31 db                	xor    %ebx,%ebx
    1106:	66 2e 0f 1f 84 00 00 	cs nopw 0x0(%rax,%rax,1)
    110d:	00 00 00
    1110:	48 89 ea             	mov    %rbp,%rdx
    1113:	49 8d 34 1c          	lea    (%r12,%rbx,1),%rsi
    1117:	bf 01 00 00 00       	mov    $0x1,%edi
    111c:	48 29 da             	sub    %rbx,%rdx
    111f:	e8 0c ff ff ff       	call   1030 <write@plt>
    1124:	48 85 c0             	test   %rax,%rax
