# usage: [MSFS_SDK="C:/MSFS 2024 SDK"] [OUT=file.wasm] [EXTRA=-DDY_DAYS=0.02] bash mkwasm_win.sh [other modules that run in the simulator, to compare imports]
# module for MSFS 2024, built on Windows with the compiler and the headers that the SDK brings along (Git Bash and Node.js are all it needs besides). mkwasm.sh is the version for Linux.
set -e; cd "$(dirname "$0")"; export MSYS2_ARG_CONV_EXCL='*'; SDK="${MSFS_SDK:-C:/MSFS 2024 SDK}"; B="$SDK/WASM/llvm/bin"; H="$SDK/WASM/wasi-sysroot/include"; LB="$SDK/WASM/wasi-sysroot/lib/wasm32-wasi"; W="$(cygpath -m "$(mktemp -d)")"; OUT="${OUT:-../modul/japan-shinkansen.wasm}"
R=$(ls -d "$SDK"/WASM/llvm/lib/clang/*/include | head -1)
F=(--driver-mode=gcc --target=wasm32-unknown-wasi -nostdinc -isystem "$H/c++/v1" -isystem "$R" -isystem "$H" -I "$SDK/WASM/include" -I "$SDK/SimConnect SDK/include" -D_MSFS_WASM=1 -D__wasi__ -D_LIBCPP_HAS_NO_THREADS -D_WINDLL -D_MBCS -D_WASI_EMULATED_MMAN -DN700S_WASM -mthread-model single -fno-exceptions -fms-extensions -fvisibility=hidden -ffunction-sections -fdata-sections -mcpu=mvp -O2 $EXTRA)
"$B/clang-cl.exe" "${F[@]}" '-D_LIBCPP_EXTERN_TEMPLATE(...)=' -xc++ -std=c++17 -Wno-ignored-attributes -Wno-deprecated -c engine.cpp -o "$W/engine.o"
"$B/clang-cl.exe" --driver-mode=gcc --target=wasm32-unknown-wasi -mcpu=mvp -c daten.S -o "$W/daten.o"
"$B/wasm-ld.exe" --no-entry --allow-undefined --export module_init --export module_deinit --export malloc --export free --export __wasm_call_ctors --export-table --gc-sections --strip-all -O2 -z stack-size=1048576 "$W/engine.o" "$W/daten.o" "$SDK/WASM/WasmVersions/MSFS_WasmVersions.a" -L "$LB" -lc++ -lc++abi -lc "$LB/libclang_rt.builtins-wasm32.a" -o "$OUT"
rm -rf "$W"; ls -la "$OUT"
# only imports that modules running in the simulator use as well
node -e 'const fs=require("fs"),W=WebAssembly.Module,I=f=>W.imports(new W(fs.readFileSync(f))).map(x=>x.name);const r=process.argv.slice(2),ok=new Set(r.flatMap(I)),u=I(process.argv[1]).filter(x=>!ok.has(x));console.log(r.length?"imports not found in the reference modules:":"imports:",u.length?u.join(" "):"none")' "$OUT" "$@"
