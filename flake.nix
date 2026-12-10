{
  description = "OOP Python Banking System with flake-parts, SQLite, Tkinter GUI, and PyInstaller";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    flake-parts.url = "github:hercules-ci/flake-parts";
  };

  outputs = inputs@{ flake-parts, ... }:
    flake-parts.lib.mkFlake { inherit inputs; } {
      systems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];

      perSystem = { pkgs, ... }:
        let
          pythonEnv = pkgs.python312.withPackages (ps: with ps; [
            pytest
            pyinstaller
            tkinter
          ]);
        in
        {
          devShells.default = pkgs.mkShell {
            packages = [
              pythonEnv
              pkgs.git
              pkgs.ruff
            ];
            shellHook = ''
              echo "OOP Banking System dev shell ready (Python $(python --version | awk '{print $2}'))"
              echo "Run 'pytest' for tests or 'pyinstaller --onefile --windowed --name ApexVaultBanking banking/main.py' to build."
            '';
          };

          packages.default = pkgs.stdenv.mkDerivation {
            pname = "apex-vault-banking";
            version = "1.0.0";
            src = ./.;
            nativeBuildInputs = [ pythonEnv pkgs.pyinstaller ];
            buildPhase = ''
              export HOME=$TMPDIR
              pyinstaller --noconfirm --onefile --windowed --name ApexVaultBanking banking/main.py
            '';
            installPhase = ''
              mkdir -p $out/bin
              cp dist/ApexVaultBanking $out/bin/apex-vault-banking
            '';
          };
        };
    };
}
