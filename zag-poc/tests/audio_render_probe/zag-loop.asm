  40021f:	48 8b 85 c8 ff ff ff 	mov    -0x38(%rbp),%rax
  400226:	48 89 c1             	mov    %rax,%rcx
  400229:	5a                   	pop    %rdx
  40022a:	48 81 f9 00 00 00 00 	cmp    $0x0,%rcx
  400231:	0f 8c 0e 00 00 00    	jl     0x400245
  400237:	48 39 d1             	cmp    %rdx,%rcx
  40023a:	0f 8d 05 00 00 00    	jge    0x400245
  400240:	e9 2e 00 00 00       	jmp    0x400273
  400245:	48 c7 c0 01 00 00 00 	mov    $0x1,%rax
  40024c:	48 c7 c7 02 00 00 00 	mov    $0x2,%rdi
  400253:	48 c7 c6 00 00 00 04 	mov    $0x4000000,%rsi
  40025a:	48 c7 c2 21 00 00 00 	mov    $0x21,%rdx
  400261:	0f 05                	syscall
  400263:	48 c7 c0 3c 00 00 00 	mov    $0x3c,%rax
  40026a:	48 c7 c7 01 00 00 00 	mov    $0x1,%rdi
  400271:	0f 05                	syscall
  400273:	58                   	pop    %rax
  400274:	48 c7 c2 08 00 00 00 	mov    $0x8,%rdx
  40027b:	48 0f af ca          	imul   %rdx,%rcx
  40027f:	48 01 c8             	add    %rcx,%rax
  400282:	50                   	push   %rax
  400283:	48 8b 85 d8 ff ff ff 	mov    -0x28(%rbp),%rax
  40028a:	48 89 85 b8 ff ff ff 	mov    %rax,-0x48(%rbp)
  400291:	dd 85 b8 ff ff ff    	fldl   -0x48(%rbp)
  400297:	d9 fe                	fsin
  400299:	dd 9d b8 ff ff ff    	fstpl  -0x48(%rbp)
  40029f:	48 8b 85 b8 ff ff ff 	mov    -0x48(%rbp),%rax
  4002a6:	48 89 85 c0 ff ff ff 	mov    %rax,-0x40(%rbp)
  4002ad:	48 b8 00 00 00 00 00 	movabs $0x3fe0000000000000,%rax
  4002b4:	00 e0 3f
  4002b7:	48 89 85 b0 ff ff ff 	mov    %rax,-0x50(%rbp)
  4002be:	48 8b bd c0 ff ff ff 	mov    -0x40(%rbp),%rdi
  4002c5:	48 8b b5 b0 ff ff ff 	mov    -0x50(%rbp),%rsi
  4002cc:	e8 2b fe ff ff       	call   0x4000fc
  4002d1:	59                   	pop    %rcx
  4002d2:	48 89 81 00 00 00 00 	mov    %rax,0x0(%rcx)
  4002d9:	48 8b 85 d8 ff ff ff 	mov    -0x28(%rbp),%rax
  4002e0:	50                   	push   %rax
  4002e1:	48 8b 85 d0 ff ff ff 	mov    -0x30(%rbp),%rax
  4002e8:	48 89 c1             	mov    %rax,%rcx
  4002eb:	58                   	pop    %rax
  4002ec:	66 48 0f 6e c0       	movq   %rax,%xmm0
  4002f1:	66 48 0f 6e c9       	movq   %rcx,%xmm1
  4002f6:	f2 0f 58 c1          	addsd  %xmm1,%xmm0
  4002fa:	66 48 0f 7e c0       	movq   %xmm0,%rax
  4002ff:	48 89 85 d8 ff ff ff 	mov    %rax,-0x28(%rbp)
  400306:	48 8b 85 c8 ff ff ff 	mov    -0x38(%rbp),%rax
  40030d:	48 81 c0 01 00 00 00 	add    $0x1,%rax
  400314:	48 b9 ff ff ff ff 00 	movabs $0xffffffff,%rcx
  40031b:	00 00 00
  40031e:	48 21 c8             	and    %rcx,%rax
  400321:	48 b9 00 00 00 80 00 	movabs $0x80000000,%rcx
  400328:	00 00 00
  40032b:	48 31 c8             	xor    %rcx,%rax
  40032e:	48 29 c8             	sub    %rcx,%rax
  400331:	48 b9 ff ff ff ff 00 	movabs $0xffffffff,%rcx
  400338:	00 00 00
  40033b:	48 21 c8             	and    %rcx,%rax
  40033e:	48 b9 00 00 00 80 00 	movabs $0x80000000,%rcx
  400345:	00 00 00
  400348:	48 31 c8             	xor    %rcx,%rax
  40034b:	48 29 c8             	sub    %rcx,%rax
  40034e:	48 89 85 c8 ff ff ff 	mov    %rax,-0x38(%rbp)
  400355:	e9 8e fe ff ff       	jmp    0x4001e8
  40035a:	48 c7 c0 00 00 00 00 	mov    $0x0,%rax
  400361:	48 89 c3             	mov    %rax,%rbx
  400364:	e9 00 00 00 00       	jmp    0x400369
