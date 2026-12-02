#MenuTitle: 👥 Entrar em projeto da equipe
# encoding: utf-8
import subprocess, os, traceback
from AppKit import (
	NSAlert, NSTextField, NSAlertFirstButtonReturn,
	NSOpenPanel, NSModalResponseOK,
)

_GIT_SAFE = ["-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"]
_GIT_PROTO = ["-c", "protocol.allow=never", "-c", "protocol.https.allow=always"]

import re as _re
_URL_GITHUB = _re.compile(
	r'^https://github\.com/[A-Za-z0-9_.\-]+/[A-Za-z0-9_.\-]+(\.git)?$'
)

def validar_url(url):
	return bool(_URL_GITHUB.match(url.strip()))

def alerta(titulo, msg):
	a = NSAlert.alloc().init()
	a.setMessageText_(titulo)
	a.setInformativeText_(str(msg))
	a.addButtonWithTitle_("OK")
	a.runModal()

def pedir_texto(titulo, msg, placeholder):
	a = NSAlert.alloc().init()
	a.setMessageText_(titulo)
	a.setInformativeText_(str(msg))
	a.addButtonWithTitle_("OK")
	a.addButtonWithTitle_("Cancelar")
	campo = NSTextField.alloc().initWithFrame_(((0, 0), (400, 24)))
	campo.setPlaceholderString_(placeholder)
	a.setAccessoryView_(campo)
	a.window().setInitialFirstResponder_(campo)
	if a.runModal() == NSAlertFirstButtonReturn:
		return campo.stringValue().strip()
	return None

def git(args, pasta):
	return subprocess.run(
		["git"] + _GIT_SAFE + args,
		cwd=pasta, capture_output=True, text=True, timeout=120,
		env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
	)

def escolher_pasta(msg):
	panel = NSOpenPanel.openPanel()
	panel.setCanChooseFiles_(False)
	panel.setCanChooseDirectories_(True)
	panel.setCanCreateDirectories_(True)
	panel.setPrompt_("Escolher")
	panel.setMessage_(msg)
	if panel.runModal() == NSModalResponseOK:
		return panel.URL().path()
	return None

def achar_glyphs(pasta):
	for f in os.listdir(pasta):
		if f.endswith(".glyphs"):
			return os.path.join(pasta, f)
	return None

def erro_acesso():
	alerta(
		"Sem acesso ao projeto",
		"Não foi possível acessar o endereço informado.\n\n"
		"Se o projeto for privado, instale o GitHub Desktop e entre na sua conta — "
		"ele cuida da autenticação automaticamente.\n\n"
		"github.com/apps/desktop"
	)

# ── fluxo principal ──────────────────────────────────────────────────────────

try:
	a = NSAlert.alloc().init()
	a.setMessageText_("👥 Entrar em projeto da equipe")
	a.setInformativeText_("Você já tem o arquivo da fonte no seu computador?")
	a.addButtonWithTitle_("Sim, já tenho o arquivo")
	a.addButtonWithTitle_("Não, preciso baixar")
	a.addButtonWithTitle_("Cancelar")
	resp = a.runModal()

	if resp == 1002:
		raise SystemExit

	url = pedir_texto(
		"Endereço do projeto",
		"Cole o endereço do projeto no GitHub\n(peça para quem criou o projeto):",
		"https://github.com/usuario/nome-da-fonte.git"
	)
	if not url:
		raise SystemExit

	if not validar_url(url):
		alerta("Endereço inválido", "O endereço deve ser no formato:\nhttps://github.com/usuario/nome-do-projeto")
		raise SystemExit

	# ── Já tem o arquivo ──────────────────────────────────────────────────────
	if resp == NSAlertFirstButtonReturn:
		fonte = Glyphs.font
		if not fonte or not fonte.filepath:
			alerta("Abra o arquivo primeiro", "Abra o arquivo .glyphs da fonte no Glyphs antes de continuar.")
			raise SystemExit

		pasta = os.path.dirname(str(fonte.filepath))

		if git(["rev-parse", "--is-inside-work-tree"], pasta).returncode != 0:
			git(["init"], pasta)
			git(["checkout", "-b", "main"], pasta)

		if git(["remote"], pasta).stdout.strip():
			alerta("Já conectado", "Esta fonte já está conectada a um projeto online.")
			raise SystemExit

		git(["remote", "add", "--", "origin", url], pasta)
		r = git(["fetch", "origin"], pasta)

		if r.returncode != 0:
			git(["remote", "remove", "origin"], pasta)
			erro_acesso()
			raise SystemExit

		git(["branch", "--set-upstream-to=origin/main", "main"], pasta)
		git(["pull", "--allow-unrelated-histories", "-X", "ours"], pasta)
		alerta("✅ Conectado!", "Agora você está no projeto da equipe.\nUse 💾 Salvar minha versão para registrar e enviar seu trabalho.")

	# ── Não tem o arquivo ─────────────────────────────────────────────────────
	else:
		pasta_destino = escolher_pasta("Onde salvar a fonte da equipe?")
		if not pasta_destino:
			raise SystemExit

		nome_repo = url.rstrip("/").replace(".git", "").split("/")[-1]
		destino = os.path.join(pasta_destino, nome_repo)

		r = subprocess.run(
			["git"] + _GIT_SAFE + _GIT_PROTO + ["clone", "--", url, destino],
			capture_output=True, text=True, timeout=120,
			env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
		)

		if r.returncode != 0:
			erro_acesso()
			raise SystemExit

		arq = achar_glyphs(destino)
		if arq:
			Glyphs.open(arq)
			alerta("✅ Pronto!", "Projeto baixado e aberto.\nUse 💾 Salvar minha versão para registrar e enviar seu trabalho.")
		else:
			alerta("✅ Projeto baixado!", f"Arquivos salvos em:\n{destino}\n\nAbra o arquivo .glyphs manualmente no Glyphs.")

except SystemExit:
	pass
except Exception:
	alerta("Algo deu errado", traceback.format_exc())
