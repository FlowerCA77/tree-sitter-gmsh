use std::env;

fn main() {
    let lib_dir = env::var("LEX_THEIF_LIB_DIR").expect("LEX_THEIF_LIB_DIR is not set");

    println!("cargo:rustc-link-search=native={lib_dir}");
    println!("cargo:rustc-link-lib=static=lex_theif");

    // macOS C++ runtime
    println!("cargo:rustc-link-lib=dylib=c++");

    println!("cargo:rerun-if-changed={lib_dir}/liblex_theif.a");
    println!("cargo:rerun-if-env-changed=LEX_THEIF_LIB_DIR");
}
