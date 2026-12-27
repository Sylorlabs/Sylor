    10b3:	0f 1f 44 00 00       	nopl   0x0(%rax,%rax,1)
    10b8:	c5 fb 11 4c 24 08    	vmovsd %xmm1,0x8(%rsp)
    10be:	c5 fb 10 1d 4a 0f 00 	vmovsd 0xf4a(%rip),%xmm3        # 2010 <_IO_stdin_used+0x10>
    10c5:	00
    10c6:	48 83 c0 08          	add    $0x8,%rax
    10ca:	c5 f3 58 ca          	vaddsd %xmm2,%xmm1,%xmm1
    10ce:	dd 44 24 08          	fldl   0x8(%rsp)
    10d2:	d9 fe                	fsin
    10d4:	dd 5c 24 08          	fstpl  0x8(%rsp)
    10d8:	c5 e3 59 44 24 08    	vmulsd 0x8(%rsp),%xmm3,%xmm0
    10de:	c5 fb 11 40 f8       	vmovsd %xmm0,-0x8(%rax)
    10e3:	48 39 c2             	cmp    %rax,%rdx
    10e6:	75 d0                	jne    10b8 <main+0x68>
    10e8:	45 31 ff             	xor    %r15d,%r15d
    10eb:	0f 1f 44 00 00       	nopl   0x0(%rax,%rax,1)
    10f0:	48 89 da             	mov    %rbx,%rdx
    10f3:	4a 8d 74 3d 00       	lea    0x0(%rbp,%r15,1),%rsi
    10f8:	bf 01 00 00 00       	mov    $0x1,%edi
    10fd:	4c 29 fa             	sub    %r15,%rdx
    1100:	e8 2b ff ff ff       	call   1030 <write@plt>
