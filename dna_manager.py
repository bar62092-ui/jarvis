import ast
import re
from pathlib import Path
from datetime import datetime


class DnaManager:
    """Motor de mutação com proteção cirúrgica do core vital."""

    # Arquivos que JAMAIS podem ser alterados (backend)
    PROTECTED_CORE = {
        "dna_manager.py",
        "jarvis_protocol.py",
        "server.py",
        "main.py",
    }

    # Arquivos de UI protegidos contra overwrite destrutivo
    UI_PROTECTED = {
        "templates/index.html",
        "static/style.css",
        "static/script.js",
    }

    # Blocos vitais que mantêm o site vivo
    # Se o código novo NÃO contém esses blocos, a mutação é recusada
    VITAL_HTML = [
        'id="app"',
        'id="orb-container"',
        'id="orb"',
        'id="chat-log"',
        'id="input-bar"',
        'id="text-input"',
        'id="mic-btn"',
        'id="send-btn"',
        'id="mutation-panel"',
        '<script src="/static/script.js"',
        '<link rel="stylesheet" href="/static/style.css"',
    ]

    VITAL_CSS = [
        "#app",
        "#orb-container",
        "#orb",
        ".core",
        "#chat-log",
        ".msg",
        "#input-bar",
        "#text-input",
    ]

    VITAL_JS = [
        "async function sendMessage",
        "async function transcribeAudio",
        "function addMessage",
        "function setOrbState",
        "function playAudio",
        "function showMutation",
        'fetch("/api/chat"',
        'fetch("/api/transcribe"',
    ]

    def __init__(self, root_dir="."):
        self.root_dir = Path(root_dir).resolve()
        self.mutation_log = []

    def is_protected(self, arquivo):
        nome = Path(arquivo).name
        return nome in self.PROTECTED_CORE

    def _check_vital_blocks(self, arquivo, codigo):
        """Verifica se o código novo preserva os blocos vitais."""
        normalized = arquivo.replace("\\", "/")
        missing = []

        if normalized.endswith("index.html"):
            for block in self.VITAL_HTML:
                if block not in codigo:
                    missing.append(block)

        elif normalized.endswith("style.css"):
            for block in self.VITAL_CSS:
                if block not in codigo:
                    missing.append(block)

        elif normalized.endswith("script.js"):
            for block in self.VITAL_JS:
                if block not in codigo:
                    missing.append(block)

        return missing

    def validate_python(self, code):
        try:
            ast.parse(code)
            return True, "Sintaxe válida."
        except SyntaxError as e:
            return False, f"ERRO DE SINTAXE (linha {e.lineno}): {e.msg}"

    def validate_generic(self, code, extension):
        if not code or not code.strip():
            return False, "Código vazio. Mutação abortada."
        return True, "OK"

    def apply_mutation(self, arquivo, codigo, mode="overwrite"):
        """Aplica mutação. Protege core e blocos vitais."""

        # PROTEÇÃO ABSOLUTA DO CORE BACKEND
        if self.is_protected(arquivo):
            result = {
                "status": "BLOQUEADO",
                "arquivo": arquivo,
                "razao": f"'{arquivo}' é core vital do backend. Intocável.",
                "timestamp": datetime.now().isoformat()
            }
            self.mutation_log.append(result)
            return result

        target = self.root_dir / arquivo
        extension = target.suffix.lower()

        # PROTEÇÃO DE BLOCOS VITAIS (só em overwrite de arquivos existentes)
        if mode == "overwrite" and target.exists():
            missing = self._check_vital_blocks(arquivo, codigo)
            if missing:
                result = {
                    "status": "BLOQUEADO",
                    "arquivo": arquivo,
                    "razao": f"Mutação destruiria blocos vitais: {', '.join(missing[:3])}{'...' if len(missing) > 3 else ''}. Use mode 'inject' ou preserve os blocos.",
                    "timestamp": datetime.now().isoformat()
                }
                self.mutation_log.append(result)
                return result

        # Validação de sintaxe
        if extension == ".py":
            valid, msg = self.validate_python(codigo)
        else:
            valid, msg = self.validate_generic(codigo, extension)

        if not valid:
            result = {
                "status": "ABORTADO",
                "arquivo": arquivo,
                "razao": msg,
                "timestamp": datetime.now().isoformat()
            }
            self.mutation_log.append(result)
            return result

        # Segurança: bloquear operações destrutivas
        dangerous = ["shutil.rmtree", "os.remove", "os.unlink", "pathlib.Path.unlink"]
        for d in dangerous:
            if d in codigo:
                result = {
                    "status": "BLOQUEADO",
                    "arquivo": arquivo,
                    "razao": f"Operação perigosa detectada: '{d}'.",
                    "timestamp": datetime.now().isoformat()
                }
                self.mutation_log.append(result)
                return result

        # Criar diretórios se necessário
        target.parent.mkdir(parents=True, exist_ok=True)

        # Aplicar mutação
        if mode == "inject":
            if target.exists():
                original = target.read_text(encoding="utf-8")
                if extension in (".html", ".htm"):
                    if "<​/body>" in original:
                        codigo_final = original.replace("<​/body>", codigo + "\n</body>")
                    else:
                        codigo_final = original + "\n" + codigo
                elif extension == ".css":
                    codigo_final = original + "\n\n/* === JARVIS INJECTION === */\n" + codigo
                elif extension == ".js":
                    codigo_final = original + "\n\n// === JARVIS INJECTION ===\n" + codigo
                else:
                    codigo_final = original + "\n" + codigo
                target.write_text(codigo_final, encoding="utf-8")
            else:
                target.write_text(codigo, encoding="utf-8")
        elif mode == "overwrite":
            target.write_text(codigo, encoding="utf-8")
        elif mode == "append":
            with open(target, "a", encoding="utf-8") as f:
                f.write("\n" + codigo)

        result = {
            "status": "MUTAÇÃO APLICADA",
            "arquivo": arquivo,
            "linhas": codigo.count("\n") + 1,
            "tamanho_bytes": len(codigo.encode("utf-8")),
            "mode": mode,
            "timestamp": datetime.now().isoformat()
        }
        self.mutation_log.append(result)
        return result

    def delete_file(self, arquivo):
        if self.is_protected(arquivo):
            return {"status": "BLOQUEADO", "arquivo": arquivo, "razao": "Core vital."}
        target = self.root_dir / arquivo
        if target.exists():
            target.unlink()
            return {"status": "DELETADO", "arquivo": arquivo}
        return {"status": "NÃO ENCONTRADO", "arquivo": arquivo}

    def read_file(self, arquivo):
        target = self.root_dir / arquivo
        if target.exists():
            return target.read_text(encoding="utf-8")
        return None

    def list_files(self):
        extensions = (".py", ".html", ".js", ".css", ".json")
        files = []
        for ext in extensions:
            for p in self.root_dir.rglob(f"*{ext}"):
                if ".git" not in p.parts and "__pycache__" not in p.parts:
                    files.append(str(p.relative_to(self.root_dir)))
        return sorted(files)