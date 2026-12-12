# Windows IL2CPP の C++ と逆アセンブル

[条件と再現手順](README.md)。「CC CC」で始まる末尾のパディング 1 行と行末の空白を省きました。

# unibench codegen --cpp

## SumBenchmarks_ForLoop_mEFC3815553D5D43A104D6F4F34CB131E12A327E1

C++: il2cppOutput\UniBench.Samples.CompareImplementations.cpp:635
```cpp
IL2CPP_EXTERN_C IL2CPP_METHOD_ATTR int64_t SumBenchmarks_ForLoop_mEFC3815553D5D43A104D6F4F34CB131E12A327E1 (Int32U5BU5D_t19C97395396A72ECAF310612F0760F165060314C* ___0_values, const RuntimeMethod* method)
{
	int64_t V_0 = 0;
	int32_t V_1 = 0;
	{
		V_0 = ((int64_t)0);
		V_1 = 0;
		goto IL_0012;
	}

IL_0007:
	{
		int64_t L_0 = V_0;
		Int32U5BU5D_t19C97395396A72ECAF310612F0760F165060314C* L_1 = ___0_values;
		int32_t L_2 = V_1;
		NullCheck(L_1);
		int32_t L_3 = L_2;
		int32_t L_4 = (L_1)->GetAt(static_cast<il2cpp_array_size_t>(L_3));
		V_0 = ((int64_t)il2cpp_codegen_add(L_0, ((int64_t)L_4)));
		int32_t L_5 = V_1;
		V_1 = ((int32_t)il2cpp_codegen_add(L_5, 1));
	}

IL_0012:
	{
		int32_t L_6 = V_1;
		Int32U5BU5D_t19C97395396A72ECAF310612F0760F165060314C* L_7 = ___0_values;
		NullCheck(L_7);
		if ((((int32_t)L_6) < ((int32_t)((int32_t)(((RuntimeArray*)L_7)->max_length)))))
		{
			goto IL_0007;
		}
	}
	{
		int64_t L_8 = V_0;
		return L_8;
	}
}
```

## SumBenchmarks_Foreach_m6409EB4FBFFD2C8EA1FC4C5F7E5BFB0AB3DCFA2F

C++: il2cppOutput\UniBench.Samples.CompareImplementations.cpp:673
```cpp
IL2CPP_EXTERN_C IL2CPP_METHOD_ATTR int64_t SumBenchmarks_Foreach_m6409EB4FBFFD2C8EA1FC4C5F7E5BFB0AB3DCFA2F (Int32U5BU5D_t19C97395396A72ECAF310612F0760F165060314C* ___0_values, const RuntimeMethod* method)
{
	int64_t V_0 = 0;
	Int32U5BU5D_t19C97395396A72ECAF310612F0760F165060314C* V_1 = NULL;
	int32_t V_2 = 0;
	int32_t V_3 = 0;
	{
		V_0 = ((int64_t)0);
		Int32U5BU5D_t19C97395396A72ECAF310612F0760F165060314C* L_0 = ___0_values;
		V_1 = L_0;
		V_2 = 0;
		goto IL_0016;
	}

IL_0009:
	{
		Int32U5BU5D_t19C97395396A72ECAF310612F0760F165060314C* L_1 = V_1;
		int32_t L_2 = V_2;
		NullCheck(L_1);
		int32_t L_3 = L_2;
		int32_t L_4 = (L_1)->GetAt(static_cast<il2cpp_array_size_t>(L_3));
		V_3 = L_4;
		int64_t L_5 = V_0;
		int32_t L_6 = V_3;
		V_0 = ((int64_t)il2cpp_codegen_add(L_5, ((int64_t)L_6)));
		int32_t L_7 = V_2;
		V_2 = ((int32_t)il2cpp_codegen_add(L_7, 1));
	}

IL_0016:
	{
		int32_t L_8 = V_2;
		Int32U5BU5D_t19C97395396A72ECAF310612F0760F165060314C* L_9 = V_1;
		NullCheck(L_9);
		if ((((int32_t)L_8) < ((int32_t)((int32_t)(((RuntimeArray*)L_9)->max_length)))))
		{
			goto IL_0009;
		}
	}
	{
		int64_t L_10 = V_0;
		return L_10;
	}
}
```

# unibench codegen --asm

## SumBenchmarks_ForLoop_mEFC3815553D5D43A104D6F4F34CB131E12A327E1

x64: GameAssembly.dll at 0x1805D9710, 27 instructions, starting 16 bytes into a 64-byte block
Loop 0x1805D9730-0x1805D9749: 26 bytes, head 48 bytes into a 64-byte block, crossing a 64-byte boundary
```asm
00000001805D9710: sub         rsp,28h
00000001805D9714: xor         r8d,r8d
00000001805D9717: mov         edx,r8d
00000001805D971A: mov         eax,r8d
00000001805D971D: test        rcx,rcx
00000001805D9720: je          00000001805D9752
00000001805D9722: mov         r9d,dword ptr [rcx+18h]
00000001805D9726: add         rcx,20h
00000001805D972A: nop         word ptr [rax+rax]
00000001805D9730: cmp         eax,r9d
00000001805D9733: jge         00000001805D974A
00000001805D9735: cmp         edx,r9d
00000001805D9738: jae         00000001805D9758
00000001805D973A: movsxd      rax,dword ptr [rcx]
00000001805D973D: inc         edx
00000001805D973F: add         r8,rax
00000001805D9742: mov         eax,edx
00000001805D9744: add         rcx,4
00000001805D9748: jmp         00000001805D9730
00000001805D974A: mov         rax,r8
00000001805D974D: add         rsp,28h
00000001805D9751: ret
00000001805D9752: call        ?il2cpp_codegen_raise_null_reference_exception@@YAXXZ
00000001805D9757: int         3
00000001805D9758: call        ?il2cpp_codegen_raise_index_out_of_range_exception@@YAXXZ
00000001805D975D: int         3
```

## SumBenchmarks_Foreach_m6409EB4FBFFD2C8EA1FC4C5F7E5BFB0AB3DCFA2F

x64: 0x1805D9710, the same code as SumBenchmarks_ForLoop_mEFC3815553D5D43A104D6F4F34CB131E12A327E1. The linker folded identical machine code into one function, so both names run these instructions.
