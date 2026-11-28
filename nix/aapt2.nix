# aapt2 as the Android Gradle plugin would download it (Google's Maven, Linux x86_64 only);
# see x86-64.nix. Gradle is pointed at bin/aapt2 (android.aapt2FromMavenOverride).
{ stdenvNoCC, fetchurl, unzip, x86 }:
stdenvNoCC.mkDerivation {
  pname = "aapt2";
  version = "8.13.2-14304508";
  src = fetchurl {
    url = "https://dl.google.com/android/maven2/com/android/tools/build/aapt2/8.13.2-14304508/aapt2-8.13.2-14304508-linux.jar";
    hash = "sha256-g5YJ1td21t1goCqld9lxk84+ZQzx3qq/BiMh4ju9a/Y=";
  };
  nativeBuildInputs = [ unzip ];
  dontConfigure = true;
  dontBuild = true;
  dontFixup = true;
  unpackPhase = "unzip -q $src aapt2";
  installPhase = ''
    mkdir -p $out/libexec $out/bin
    install -m 755 aapt2 $out/libexec/aapt2
    ${x86.patchPrograms "$out/libexec/aapt2"}
    cat > $out/bin/aapt2 <<EOF
    #!${x86.shell}
    ${x86.run "$out/libexec/aapt2"} "\$@"
    EOF
    chmod +x $out/bin/aapt2
  '';
}
