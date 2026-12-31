# usage: MSFS_SDK=... WASI13=... [EXTRA=-DDY_DAYS=0.02 for a test module with frequent Doctor Yellow] mkwasm.sh [other modules that run in the simulator, to compare imports]
# module for MSFS 2024; needs the include and library folders of the SDK (WASM) and the C++ headers of wasi-sdk 13
cd "$(dirname "$0")"; SDK="${MSFS_SDK:?folder of the MSFS 2024 SDK}"; H="${WASI13:?folder of wasi-sdk 13}/wasi-sysroot/include"; [ $# -gt 0 ] || echo "note: no reference modules given, imports are only listed"; LB=$SDK/WASM/wasi-sysroot/lib/wasm32-wasi; mkdir -p /tmp/wo
rm -rf /tmp/inc; mkdir -p /tmp/inc/bits; cp -r "$SDK"/WASM/include/MSFS /tmp/inc/; chmod -R u+w /tmp/inc; sed -i 's#bits\\alltypes.h#bits/alltypes.h#' $(grep -rl 'bits\\' /tmp/inc)
F="--target=wasm32-unknown-wasi -nostdinc -isystem $H/c++/v1 -isystem /usr/lib/llvm-18/lib/clang/18/include -isystem $H -I /tmp/inc -I $SDK/SimConnect\ SDK/include -D_MSFS_WASM=1 -D__wasi__ -D_LIBCPP_HAS_NO_THREADS -D_WINDLL -D_MBCS -D_WASI_EMULATED_MMAN -DN700S_WASM -mthread-model single -fno-exceptions -fms-extensions -fvisibility=hidden -ffunction-sections -fdata-sections -mcpu=mvp -O2 $EXTRA"
eval clang-18 $F "-D'_LIBCPP_EXTERN_TEMPLATE(...)='" -std=c++17 -Wno-ignored-attributes -Wno-deprecated -c engine.cpp -o /tmp/wo/engine.o || exit 1
clang-18 --target=wasm32-unknown-wasi -mcpu=mvp -c daten.S -o /tmp/wo/daten.o || exit 1
wasm-ld-18 --no-entry --allow-undefined --export module_init --export module_deinit --export malloc --export free --export __wasm_call_ctors --export-table --gc-sections --strip-all -O2 -z stack-size=1048576 /tmp/wo/engine.o /tmp/wo/daten.o $SDK/WASM/WasmVersions/MSFS_WasmVersions.a -L $LB -lc++ -lc++abi -lc $LB/libclang_rt.builtins-wasm32.a -o ../modul/japan-shinkansen.wasm && ls -la ../modul/japan-shinkansen.wasm

# only imports that modules running in the simulator use as well, and no instructions beyond the basic set
node -e 'const fs=require("fs"),W=WebAssembly.Module,I=f=>W.imports(new W(fs.readFileSync(f))).map(x=>x.name);const ok=new Set(process.argv.slice(2).flatMap(I));const u=I(process.argv[1]).filter(x=>!ok.has(x));console.log("imports not found in the reference modules:",u.length?u.join(" "):"none")' ../modul/japan-shinkansen.wasm "$@"
echo "instructions beyond the basic set: $(llvm-objdump-18 -d /tmp/wo/engine.o | grep -cE 'extend(8|16|32)_s|memory\.(copy|fill)|trunc_sat|ref\.|table\.')"
