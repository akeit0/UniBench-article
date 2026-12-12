## SumCode_ForLoop_mD099A056CC0858EF2253262A7FB80ED1DA8EDA66

arm64: GameAssembly.dylib at 0x5E2544, 87 instructions, starting 4 bytes into a 64-byte block
Loop 0x5E25C4-0x5E25F7: 52 bytes, head 4 bytes into a 64-byte block, within one 64-byte block
Loop 0x5E264C-0x5E265F: 20 bytes, head 12 bytes into a 64-byte block, within one 64-byte block
Loop 0x5E2680-0x5E268F: 16 bytes, head 0 bytes into a 64-byte block, within one 64-byte block
```asm
5e2544:      	stp	x29, x30, [sp, #-0x10]!
5e2548:      	mov	x29, sp
5e254c:      	cbz	x0, 0x5e269c <il2cpp+0x49ae50>
5e2550:      	ldr	x11, [x0, #0x18]
5e2554:      	cmp	w11, #0x1
5e2558:      	b.lt	0x5e2574 <il2cpp+0x49ad28>
5e255c:      	and	x9, x11, #0x7fffffff
5e2560:      	cmp	x9, #0x4
5e2564:      	b.hs	0x5e2584 <il2cpp+0x49ad38>
5e2568:      	mov	x10, #0x0               ; =0
5e256c:      	mov	x8, #0x0                ; =0
5e2570:      	b	0x5e2674 <il2cpp+0x49ae28>
5e2574:      	mov	x8, #0x0                ; =0
5e2578:      	mov	x0, x8
5e257c:      	ldp	x29, x30, [sp], #0x10
5e2580:      	ret
5e2584:      	cmp	x9, #0x10
5e2588:      	b.hs	0x5e2598 <il2cpp+0x49ad4c>
5e258c:      	mov	x10, #0x0               ; =0
5e2590:      	mov	x8, #0x0                ; =0
5e2594:      	b	0x5e262c <il2cpp+0x49ade0>
5e2598:      	movi.2d	v0, #0000000000000000
5e259c:      	and	x10, x11, #0x7ffffff0
5e25a0:      	movi.2d	v1, #0000000000000000
5e25a4:      	add	x8, x0, #0x50
5e25a8:      	mov	x12, x10
5e25ac:      	movi.2d	v3, #0000000000000000
5e25b0:      	movi.2d	v4, #0000000000000000
5e25b4:      	movi.2d	v5, #0000000000000000
5e25b8:      	movi.2d	v2, #0000000000000000
5e25bc:      	movi.2d	v7, #0000000000000000
5e25c0:      	movi.2d	v6, #0000000000000000
5e25c4:      	ldp	q16, q17, [x8, #-0x30]
5e25c8:      	saddw2.2d	v1, v1, v16
5e25cc:      	saddw.2d	v0, v0, v16
5e25d0:      	ldp	q16, q18, [x8, #-0x10]
5e25d4:      	saddw2.2d	v4, v4, v17
5e25d8:      	saddw.2d	v3, v3, v17
5e25dc:      	saddw2.2d	v2, v2, v16
5e25e0:      	saddw.2d	v5, v5, v16
5e25e4:      	saddw2.2d	v6, v6, v18
5e25e8:      	saddw.2d	v7, v7, v18
5e25ec:      	add	x8, x8, #0x40
5e25f0:      	subs	x12, x12, #0x10
5e25f4:      	b.ne	0x5e25c4 <il2cpp+0x49ad78>
5e25f8:      	add.2d	v0, v3, v0
5e25fc:      	add.2d	v1, v4, v1
5e2600:      	add.2d	v3, v7, v5
5e2604:      	add.2d	v0, v3, v0
5e2608:      	add.2d	v2, v6, v2
5e260c:      	add.2d	v1, v2, v1
5e2610:      	add.2d	v0, v0, v1
5e2614:      	addp.2d	d0, v0
5e2618:      	fmov	x8, d0
5e261c:      	cmp	x9, x10
5e2620:      	b.eq	0x5e2690 <il2cpp+0x49ae44>
5e2624:      	tst	x11, #0xc
5e2628:      	b.eq	0x5e2674 <il2cpp+0x49ae28>
5e262c:      	mov	x12, x10
5e2630:      	and	x10, x11, #0x7ffffffc
5e2634:      	movi.2d	v0, #0000000000000000
5e2638:      	movi.2d	v1, #0000000000000000
5e263c:      	mov.d	v1[0], x8
5e2640:      	sub	x8, x12, x10
5e2644:      	add	x11, x0, x12, lsl #2
5e2648:      	add	x11, x11, #0x20
5e264c:      	ldr	q2, [x11], #0x10
5e2650:      	saddw2.2d	v0, v0, v2
5e2654:      	saddw.2d	v1, v1, v2
5e2658:      	adds	x8, x8, #0x4
5e265c:      	b.ne	0x5e264c <il2cpp+0x49ae00>
5e2660:      	add.2d	v0, v1, v0
5e2664:      	addp.2d	d0, v0
5e2668:      	fmov	x8, d0
5e266c:      	cmp	x9, x10
5e2670:      	b.eq	0x5e2690 <il2cpp+0x49ae44>
5e2674:      	add	x11, x0, x10, lsl #2
5e2678:      	add	x11, x11, #0x20
5e267c:      	sub	x9, x9, x10
5e2680:      	ldrsw	x10, [x11], #0x4
5e2684:      	add	x8, x8, x10
5e2688:      	subs	x9, x9, #0x1
5e268c:      	b.ne	0x5e2680 <il2cpp+0x49ae34>
5e2690:      	mov	x0, x8
5e2694:      	ldp	x29, x30, [sp], #0x10
5e2698:      	ret
5e269c:      	bl	0xbbd54 <_mono_class_get_checked+0x1900>
```

## SumCode_Foreach_m208AEE4BA48F672ACFC7A598391B2536063924F5

arm64: GameAssembly.dylib at 0x5E26A0, 87 instructions, starting 32 bytes into a 64-byte block
Loop 0x5E2720-0x5E2753: 52 bytes, head 32 bytes into a 64-byte block, crossing a 64-byte boundary
Loop 0x5E27A8-0x5E27BB: 20 bytes, head 40 bytes into a 64-byte block, within one 64-byte block
Loop 0x5E27DC-0x5E27EB: 16 bytes, head 28 bytes into a 64-byte block, within one 64-byte block
```asm
5e26a0:      	stp	x29, x30, [sp, #-0x10]!
5e26a4:      	mov	x29, sp
5e26a8:      	cbz	x0, 0x5e27f8 <il2cpp+0x49afac>
5e26ac:      	ldr	x11, [x0, #0x18]
5e26b0:      	cmp	w11, #0x1
5e26b4:      	b.lt	0x5e26d0 <il2cpp+0x49ae84>
5e26b8:      	and	x9, x11, #0x7fffffff
5e26bc:      	cmp	x9, #0x4
5e26c0:      	b.hs	0x5e26e0 <il2cpp+0x49ae94>
5e26c4:      	mov	x10, #0x0               ; =0
5e26c8:      	mov	x8, #0x0                ; =0
5e26cc:      	b	0x5e27d0 <il2cpp+0x49af84>
5e26d0:      	mov	x8, #0x0                ; =0
5e26d4:      	mov	x0, x8
5e26d8:      	ldp	x29, x30, [sp], #0x10
5e26dc:      	ret
5e26e0:      	cmp	x9, #0x10
5e26e4:      	b.hs	0x5e26f4 <il2cpp+0x49aea8>
5e26e8:      	mov	x10, #0x0               ; =0
5e26ec:      	mov	x8, #0x0                ; =0
5e26f0:      	b	0x5e2788 <il2cpp+0x49af3c>
5e26f4:      	movi.2d	v0, #0000000000000000
5e26f8:      	and	x10, x11, #0x7ffffff0
5e26fc:      	movi.2d	v1, #0000000000000000
5e2700:      	add	x8, x0, #0x50
5e2704:      	mov	x12, x10
5e2708:      	movi.2d	v3, #0000000000000000
5e270c:      	movi.2d	v4, #0000000000000000
5e2710:      	movi.2d	v5, #0000000000000000
5e2714:      	movi.2d	v2, #0000000000000000
5e2718:      	movi.2d	v7, #0000000000000000
5e271c:      	movi.2d	v6, #0000000000000000
5e2720:      	ldp	q16, q17, [x8, #-0x30]
5e2724:      	saddw2.2d	v1, v1, v16
5e2728:      	saddw.2d	v0, v0, v16
5e272c:      	ldp	q16, q18, [x8, #-0x10]
5e2730:      	saddw2.2d	v4, v4, v17
5e2734:      	saddw.2d	v3, v3, v17
5e2738:      	saddw2.2d	v2, v2, v16
5e273c:      	saddw.2d	v5, v5, v16
5e2740:      	saddw2.2d	v6, v6, v18
5e2744:      	saddw.2d	v7, v7, v18
5e2748:      	add	x8, x8, #0x40
5e274c:      	subs	x12, x12, #0x10
5e2750:      	b.ne	0x5e2720 <il2cpp+0x49aed4>
5e2754:      	add.2d	v0, v3, v0
5e2758:      	add.2d	v1, v4, v1
5e275c:      	add.2d	v3, v7, v5
5e2760:      	add.2d	v0, v3, v0
5e2764:      	add.2d	v2, v6, v2
5e2768:      	add.2d	v1, v2, v1
5e276c:      	add.2d	v0, v0, v1
5e2770:      	addp.2d	d0, v0
5e2774:      	fmov	x8, d0
5e2778:      	cmp	x9, x10
5e277c:      	b.eq	0x5e27ec <il2cpp+0x49afa0>
5e2780:      	tst	x11, #0xc
5e2784:      	b.eq	0x5e27d0 <il2cpp+0x49af84>
5e2788:      	mov	x12, x10
5e278c:      	and	x10, x11, #0x7ffffffc
5e2790:      	movi.2d	v0, #0000000000000000
5e2794:      	movi.2d	v1, #0000000000000000
5e2798:      	mov.d	v1[0], x8
5e279c:      	sub	x8, x12, x10
5e27a0:      	add	x11, x0, x12, lsl #2
5e27a4:      	add	x11, x11, #0x20
5e27a8:      	ldr	q2, [x11], #0x10
5e27ac:      	saddw2.2d	v0, v0, v2
5e27b0:      	saddw.2d	v1, v1, v2
5e27b4:      	adds	x8, x8, #0x4
5e27b8:      	b.ne	0x5e27a8 <il2cpp+0x49af5c>
5e27bc:      	add.2d	v0, v1, v0
5e27c0:      	addp.2d	d0, v0
5e27c4:      	fmov	x8, d0
5e27c8:      	cmp	x9, x10
5e27cc:      	b.eq	0x5e27ec <il2cpp+0x49afa0>
5e27d0:      	add	x11, x0, x10, lsl #2
5e27d4:      	add	x11, x11, #0x20
5e27d8:      	sub	x9, x9, x10
5e27dc:      	ldrsw	x10, [x11], #0x4
5e27e0:      	add	x8, x8, x10
5e27e4:      	subs	x9, x9, #0x1
5e27e8:      	b.ne	0x5e27dc <il2cpp+0x49af90>
5e27ec:      	mov	x0, x8
5e27f0:      	ldp	x29, x30, [sp], #0x10
5e27f4:      	ret
5e27f8:      	bl	0xbbd54 <_mono_class_get_checked+0x1900>
```
