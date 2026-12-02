#MenuTitle: 🔄 Buscar versão da equipe
# encoding: utf-8
import subprocess, os, shutil, traceback
from datetime import datetime
from AppKit import NSAlert, NSAlertFirstButtonReturn

_GIT_SAFE = ["-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"]

def alerta(titulo, msg):
	a = NSAlert.alloc().init()
	a.setMessageText_(titulo)
	a.setInformativeText_(str(msg))
	a.addButtonWithTitle_("OK")
	a.runModal()

def confirmar(titulo, msg, sim="Sim", nao="Cancelar"):
	a = NSAlert.alloc().init()
	a.setMessageText_(titulo)
	a.setInformativeText_(str(msg))
	a.addButtonWithTitle_(sim)
	a.addButtonWithTitle_(nao)
	return a.runModal() == NSAlertFirstButtonReturn

def git(args, pasta):
	return subprocess.run(
		["git"] + _GIT_SAFE + args,
		cwd=pasta, capture_output=True, text=True, timeout=60,
		env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
	)

try:
	fonte = Glyphs.font
	if not fonte or not fonte.filepath:
		alerta("Fonte não encontrada", "Abra seu arquivo de fonte antes de buscar versões da equipe.")
		raise SystemExit

	pasta     = os.path.dirname(str(fonte.filepath))
	arq_fonte = str(fonte.filepath)
	nome      = os.path.basename(arq_fonte)

	if git(["rev-parse", "--is-inside-work-tree"], pasta).returncode != 0:
		alerta("Histórico não iniciado", 'Use "💾 Salvar minha versão" primeiro para iniciar o histórico desta fonte.')
		raise SystemExit

	if not git(["remote"], pasta).stdout.strip():
		alerta("Sem conexão com a equipe", 'Esta fonte ainda não está conectada à equipe.\n\nUse "💾 Salvar minha versão" para conectar ao GitHub quando salvar pela primeira vez.')
		raise SystemExit

	# Baixa o estado do servidor sem ainda aplicar nada
	r_fetch = git(["fetch", "origin"], pasta)
	if r_fetch.returncode != 0:
		alerta("Não foi possível conectar", "Verifique sua conexão com a internet e tente novamente.")
		raise SystemExit

	# Verifica quantos commits locais e remotos existem
	local_ahead  = git(["rev-list", "--count", "HEAD..@{u}"], pasta)  # commits no remoto que eu não tenho
	local_behind = git(["rev-list", "--count", "@{u}..HEAD"], pasta)  # commits meus que não enviei

	remoto_tem  = int(local_ahead.stdout.strip()  or 0) if local_ahead.returncode  == 0 else 0
	local_tem   = int(local_behind.stdout.strip() or 0) if local_behind.returncode == 0 else 0

	# Já está em dia
	if remoto_tem == 0:
		alerta("✅ Tudo em dia!", "Você já tem a versão mais recente da equipe.")
		raise SystemExit

	# Remoto tem versões novas, local não tem nada a enviar → pull simples
	if local_tem == 0:
		r = git(["pull"], pasta)
		if r.returncode == 0:
			# Recarrega o arquivo no Glyphs
			Glyphs.open(arq_fonte)
			alerta("✅ Atualizado!", "Você recebeu as versões mais recentes da equipe.")
		else:
			alerta("Não foi possível atualizar", "Tente novamente em instantes.")
		raise SystemExit

	# ── Conflito: ambos têm versões diferentes ───────────────────────────────
	ok = confirmar(
		"⚠️ Versões diferentes",
		f"Você tem {local_tem} versão(ões) salva(s) que ainda não enviou,\n"
		f"e a equipe tem {remoto_tem} versão(ões) novas.\n\n"
		f"Como o arquivo de fonte não pode ser combinado automaticamente, "
		f"a versão da equipe vai substituir a sua.\n\n"
		f"Sua versão atual será salva como cópia de segurança — você poderá abrir os dois e copiar o que precisar.\n\n"
		f"Continuar?",
		sim="Sim, trazer versão da equipe",
		nao="Cancelar"
	)
	if not ok:
		raise SystemExit

	# Faz backup do arquivo local antes de qualquer coisa
	momento    = datetime.now().strftime("%Y%m%d-%H%M%S")
	nome_base  = nome.replace(".glyphs", "")
	arq_backup = os.path.join(pasta, f"{nome_base}-minha-versao-{momento}.glyphs")
	shutil.copy2(arq_fonte, arq_backup)

	# Traz a versão da equipe, forçando o arquivo remoto
	git(["checkout", "@{u}", "--", nome], pasta)
	git(["commit", "-m", f"Atualizado para versão da equipe (minha versão salva como {os.path.basename(arq_backup)})"], pasta)

	# Recarrega no Glyphs
	Glyphs.open(arq_fonte)

	alerta(
		"✅ Versão da equipe aplicada",
		f"A versão mais recente da equipe foi aplicada.\n\n"
		f"Sua versão anterior foi salva como:\n{os.path.basename(arq_backup)}\n\n"
		f"Abra esse arquivo para recuperar o que precisar."
	)

except SystemExit:
	pass
except Exception:
	alerta("Algo deu errado", traceback.format_exc())
