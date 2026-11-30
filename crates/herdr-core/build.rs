// Crowr fork changes: read the Info.plist when the build script runs so a cached script uses the current file.
const MACOS_PLIST: &str = "../../distribution/macos-Info.plist";

fn main() {
    println!("cargo:rerun-if-changed={MACOS_PLIST}");
    if std::env::var("CARGO_CFG_TARGET_OS").as_deref() != Ok("macos") {
        return;
    }
    let plist = std::fs::read_to_string(MACOS_PLIST)
        .expect("read the macOS Info.plist")
        .replace("@VERSION@", &std::env::var("CARGO_PKG_VERSION").unwrap());
    let path = std::path::PathBuf::from(std::env::var_os("OUT_DIR").unwrap()).join("Info.plist");
    std::fs::write(&path, plist).unwrap();
    // Separate arguments preserve paths containing spaces.
    for arg in ["-sectcreate", "__TEXT", "__info_plist"] {
        println!("cargo:rustc-link-arg-bin=herdr-core=-Wl,{arg}");
    }
    println!("cargo:rustc-link-arg-bin=herdr-core={}", path.display());
}
