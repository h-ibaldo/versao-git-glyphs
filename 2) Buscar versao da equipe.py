#MenuTitle: 🔄 Buscar versão da equipe
# encoding: utf-8
import subprocess, os, traceback
from AppKit import NSAlert

def alerta(titulo, msg):
	a = NSAlert.alloc().init()
	a.setMessageText_(titulo)
	a.setInformativeText_(str(msg))
	a.addButtonWithTitle_("OK")
	a.runModal()

_GIT_SAFE = ["-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"]

def git(args, pasta):
	return subprocess.run(["git"] + _GIT_SAFE + args, cwd=pasta, capture_output=True, text=True, timeout=60)

try:
	fonte = Glyphs.font
	if not fonte or not fonte.filepath:
		alerta("Fonte não encontrada", "Abra seu arquivo de fonte antes de buscar versões da equipe.")
		raise SystemExit

	pasta = os.path.dirname(str(fonte.filepath))

	# Histórico local existe?
	if git(["rev-parse", "--is-inside-work-tree"], pasta).returncode != 0:
		alerta("Histórico não iniciado", 'Use "💾 Salvar minha versão" primeiro para iniciar o histórico desta fonte.')
		raise SystemExit

	# Conectado à equipe?
	if not git(["remote"], pasta).stdout.strip():
		alerta("Sem conexão com a equipe", 'Esta fonte ainda não está conectada a nenhuma equipe.\n\nUse "💾 Salvar minha versão" para conectar ao GitHub quando salvar pela primeira vez.')
		raise SystemExit

	# Busca
	r = git(["pull"], pasta)
	combinado = r.stdout + r.stderr

	if r.returncode == 0:
		if "already up to date" in combinado.lower() or "already up-to-date" in combinado.lower():
			alerta("✅ Tudo em dia!", "Você já tem a versão mais recente da equipe.")
		else:
			# Conta quantos commits vieram
			linhas = [l for l in r.stdout.splitlines() if l.strip() and not l.startswith("From")]
			alerta("✅ Atualizado!", "Você recebeu as versões mais recentes da equipe.")
	else:
		# Tenta especificando a branch
		r2 = git(["pull", "origin", "main"], pasta)
		if r2.returncode != 0:
			r2 = git(["pull", "origin", "master"], pasta)
		if r2.returncode == 0:
			alerta("✅ Atualizado!", "Você recebeu as versões mais recentes da equipe.")
		else:
			alerta("Não foi possível buscar", "Verifique sua conexão com a internet e tente novamente.")

except SystemExit:
	pass
except Exception:
	alerta("Algo deu errado", traceback.format_exc())
