#!/bin/zsh
set -eu
cd "${0:A:h}"
export PYTHONPATH="$PWD/src" PYTHONNOUSERSITE=1
print 'RetinaLab açılıyor… / Starting RetinaLab…'
# Preserve the developer environment when launched via the desktop symlink.
if [[ -x .venv/bin/python && -d .git ]]; then
    py="$PWD/.venv/bin/python"
else
    case "$(uname -m)" in
        arm64)
            arch=aarch64
            archive=9f29a3f22aff771cb5695eb5e3f77e359177e6d09ea0278b0aa3928ec6b63fb1
            binary=3442c0f9e86bdf9bbbe8f8d4cabf52162716644c322886ef75235bc216882f6a ;;
        x86_64)
            arch=x86_64
            archive=07fdb9ee2c47f75a690aa112499a47795d16f4d4c6003e1fb039d129a7f75f45
            binary=f4a05091babd76679eadf6c83b51aab487f28af7a9f8e2e54fa4cb0ba1f6b51a ;;
        *) print -u2 'Desteklenmeyen işlemci / Unsupported CPU'; exit 1 ;;
    esac
    runtime="$PWD/.retinalab-mac/$arch"
    mkdir -p "$runtime"
    uv="$runtime/uv"
    verify() {
        [[ -f "$1" && "$(shasum -a 256 < "$1")" == "$2  -" ]]
    }
    if ! verify "$uv" "$binary"; then
        print 'Kurulum aracı indiriliyor… / Downloading uv…'
        folder=$(mktemp -d "$runtime/setup.XXXXXXXX")
        trap 'rm -rf -- "$folder"' EXIT
        name="uv-$arch-apple-darwin"
        curl --proto '=https' --proto-redir '=https' -fL --retry 2 \
            "https://github.com/astral-sh/uv/releases/download/0.14.0/$name.tar.gz" -o "$folder/uv.tar.gz"
        verify "$folder/uv.tar.gz" "$archive" || { print -u2 'Archive SHA-256 error'; exit 1; }
        tar -xzf "$folder/uv.tar.gz" -C "$folder" "$name/uv"
        verify "$folder/$name/uv" "$binary" || { print -u2 'uv SHA-256 error'; exit 1; }
        mv -f "$folder/$name/uv" "$uv"
        rm -rf -- "$folder"
        trap - EXIT
    fi
    export UV_PROJECT_ENVIRONMENT="$runtime/env" UV_PYTHON_INSTALL_DIR="$runtime/python"
    print 'Python ve paketler hazırlanıyor… / Preparing Python and dependencies…'
    # Keep large scientific wheels reliable on slower connections.
    export UV_CONCURRENT_DOWNLOADS="${UV_CONCURRENT_DOWNLOADS:-2}"
    export UV_HTTP_TIMEOUT="${UV_HTTP_TIMEOUT:-180}"
    "$uv" sync --locked --managed-python --python 3.11 --no-dev --no-install-project
    py="$UV_PROJECT_ENVIRONMENT/bin/python"
fi
if [[ "${1:-}" == --check ]]; then
    exec "$py" -c "from streamlit.testing.v1 import AppTest; app=AppTest.from_file('app.py',default_timeout=120).run(); assert not app.exception and not app.error and len(app.metric)==5, (app.exception,app.error); print('RetinaLab OK')"
fi
print 'Durdurmak için bu pencerede Ctrl+C kullanın. / Press Ctrl+C here to stop.'
exec "$py" -m streamlit run app.py --server.address=127.0.0.1 --server.headless=false --server.showEmailPrompt=false
