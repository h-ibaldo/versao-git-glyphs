# encoding: utf-8
"""
Versão Git para Glyphs — plugin instalador.

Na inicialização, copia os scripts incluídos no bundle para a pasta
Scripts do Glyphs, onde aparecem no menu Script → Versao Git.
"""
import objc, os, shutil, traceback
from GlyphsApp.plugins import *


class VersaoGit(GeneralPlugin):

    @objc.python_method
    def settings(self):
        self.name = "Versão Git"

    @objc.python_method
    def start(self):
        try:
            self._sincronizar_scripts()
        except Exception:
            print("[VersaoGit] erro ao instalar scripts:\n" + traceback.format_exc())

    # ── instalação automática ─────────────────────────────────────────────────

    @objc.python_method
    def _sincronizar_scripts(self):
        # Scripts ficam em Contents/Resources/Scripts/Versao Git/
        here = os.path.dirname(os.path.abspath(__file__))   # Contents/Resources
        src_pasta = os.path.join(here, "Scripts", "Versao Git")

        if not os.path.isdir(src_pasta):
            print(f"[VersaoGit] pasta de scripts não encontrada: {src_pasta}")
            return

        # Instala nos dois Glyphs caso o usuário tenha ambos
        instalou = False
        for nome_app in ("Glyphs 4", "Glyphs 3", "Glyphs"):
            suporte = os.path.expanduser(
                f"~/Library/Application Support/{nome_app}"
            )
            if not os.path.isdir(suporte):
                continue
            dst_pasta = os.path.join(suporte, "Scripts", "Versao Git")
            os.makedirs(dst_pasta, exist_ok=True)
            if self._copiar_se_diferente(src_pasta, dst_pasta):
                instalou = True
                print(f"[VersaoGit] scripts atualizados em {dst_pasta}")

        if instalou:
            # Recarrega o menu Script sem precisar reiniciar
            try:
                Glyphs.reloadScripts()
            except Exception:
                pass  # método pode não existir em versões antigas

            # Avisa o usuário na primeira instalação
            from AppKit import NSAlert
            a = NSAlert.alloc().init()
            a.setMessageText_("✅ Versão Git instalado!")
            a.setInformativeText_(
                "Os scripts foram instalados com sucesso.\n\n"
                "Use o menu  Script → Versao Git  para controlar "
                "as versões das suas fontes."
            )
            a.addButtonWithTitle_("OK")
            a.runModal()

    @objc.python_method
    def _copiar_se_diferente(self, src_pasta, dst_pasta):
        """Copia arquivos .py novos ou modificados. Retorna True se copiou algo."""
        atualizou = False
        for nome in sorted(os.listdir(src_pasta)):
            if not nome.endswith(".py"):
                continue
            src = os.path.join(src_pasta, nome)
            dst = os.path.join(dst_pasta, nome)
            with open(src, "rb") as f:
                conteudo = f.read()
            if os.path.exists(dst):
                with open(dst, "rb") as f:
                    if f.read() == conteudo:
                        continue  # idêntico, pula
            with open(dst, "wb") as f:
                f.write(conteudo)
            atualizou = True
        return atualizou
