#MenuTitle: 📋 Ver histórico
# encoding: utf-8
import subprocess, os, traceback
from AppKit import NSAlert, NSScrollView, NSTextView, NSFont

def alerta(titulo, msg):
	a = NSAlert.alloc().init()
	a.setMessageText_(titulo)
	a.setInformativeText_(str(msg))
	a.addButtonWithTitle_("OK")
	a.runModal()

_GIT_SAFE = ["-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"]

def git(args, pasta):
	return subprocess.run(["git"] + _GIT_SAFE + args, cwd=pasta, capture_output=True, text=True, timeout=30)

try:
	fonte = Glyphs.font
	if not fonte or not fonte.filepath:
		alerta("Fonte não encontrada", "Abra seu arquivo de fonte para ver o histórico.")
		raise SystemExit

	pasta = os.path.dirname(str(fonte.filepath))

	if git(["rev-parse", "--is-inside-work-tree"], pasta).returncode != 0:
		alerta("Sem histórico ainda", 'Nenhuma versão foi salva ainda.\n\nUse "💾 Salvar minha versão" para começar.')
		raise SystemExit

	r = git(["log", "--format=%ad  %an  —  %s", "--date=format:%d/%m/%Y %H:%M", "-30"], pasta)

	if r.returncode != 0 or not r.stdout.strip():
		alerta("Sem histórico ainda", 'Nenhuma versão foi salva ainda.\n\nUse "💾 Salvar minha versão" para começar.')
		raise SystemExit

	a = NSAlert.alloc().init()
	a.setMessageText_("📋 Versões salvas")
	a.addButtonWithTitle_("Fechar")

	sv = NSScrollView.alloc().initWithFrame_(((0, 0), (520, 260)))
	sv.setHasVerticalScroller_(True)
	sv.setAutohidesScrollers_(True)
	sv.setBorderType_(2)

	tv = NSTextView.alloc().initWithFrame_(((0, 0), (520, 260)))
	tv.setString_(r.stdout.strip())
	tv.setEditable_(False)
	tv.setFont_(NSFont.userFixedPitchFontOfSize_(11))
	sv.setDocumentView_(tv)

	a.setAccessoryView_(sv)
	a.runModal()

except SystemExit:
	pass
except Exception:
	alerta("Algo deu errado", traceback.format_exc())
