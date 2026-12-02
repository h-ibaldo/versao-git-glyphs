#MenuTitle: 💾 Salvar minha versão
# encoding: utf-8
import subprocess, os, json, traceback
import urllib.request, urllib.error
from AppKit import (
	NSAlert, NSTextField, NSSecureTextField,
	NSAlertFirstButtonReturn,
)

# ── utilidades ───────────────────────────────────────────────────────────────

def alerta(titulo, msg):
	a = NSAlert.alloc().init()
	a.setMessageText_(titulo)
	a.setInformativeText_(str(msg))
	a.addButtonWithTitle_("OK")
	a.runModal()

def pergunta(titulo, msg, botao1="Sim", botao2="Não"):
	a = NSAlert.alloc().init()
	a.setMessageText_(titulo)
	a.setInformativeText_(str(msg))
	a.addButtonWithTitle_(botao1)
	a.addButtonWithTitle_(botao2)
	return a.runModal() == NSAlertFirstButtonReturn

def pedir_texto(titulo, msg, placeholder, oculto=False):
	a = NSAlert.alloc().init()
	a.setMessageText_(titulo)
	a.setInformativeText_(str(msg))
	a.addButtonWithTitle_("OK")
	a.addButtonWithTitle_("Cancelar")
	Cls = NSSecureTextField if oculto else NSTextField
	campo = Cls.alloc().initWithFrame_(((0, 0), (380, 24)))
	campo.setPlaceholderString_(placeholder)
	a.setAccessoryView_(campo)
	a.window().setInitialFirstResponder_(campo)
	if a.runModal() == NSAlertFirstButtonReturn:
		return campo.stringValue().strip()
	return None

_GIT_SAFE = ["-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"]

def git(args, pasta):
	return subprocess.run(["git"] + _GIT_SAFE + args, cwd=pasta, capture_output=True, text=True, timeout=60)

def keychain_ler(servico, conta):
	r = subprocess.run(
		["security", "find-generic-password", "-s", servico, "-a", conta, "-w"],
		capture_output=True, text=True
	)
	return r.stdout.strip() if r.returncode == 0 else None

def keychain_salvar(servico, conta, valor):
	# Usa a API do Keychain diretamente via ctypes para não expor o token no argv
	import ctypes, ctypes.util
	lib = ctypes.cdll.LoadLibrary(
		ctypes.util.find_library("Security") or
		"/System/Library/Frameworks/Security.framework/Security"
	)
	svc = servico.encode()
	acc = conta.encode()
	pw  = valor.encode()
	# Remove entrada anterior se existir (evita erro de duplicata)
	subprocess.run(
		["security", "delete-generic-password", "-s", servico, "-a", conta],
		capture_output=True
	)
	lib.SecKeychainAddGenericPassword(None, len(svc), svc, len(acc), acc, len(pw), pw, None)

def github(token, metodo, caminho, corpo=None):
	req = urllib.request.Request(
		f"https://api.github.com{caminho}",
		data=json.dumps(corpo).encode() if corpo else None,
		method=metodo
	)
	req.add_header("Authorization", f"token {token}")
	req.add_header("Accept", "application/vnd.github.v3+json")
	req.add_header("Content-Type", "application/json")
	try:
		with urllib.request.urlopen(req, timeout=15) as r:
			return json.loads(r.read()), None
	except urllib.error.HTTPError as e:
		try:
			msg = json.loads(e.read()).get("message", str(e))
		except Exception:
			msg = str(e)
		return None, msg
	except Exception as e:
		return None, str(e)

def config_ler(pasta):
	caminho = os.path.join(pasta, ".versaogit")
	if os.path.exists(caminho):
		try:
			with open(caminho) as f:
				return json.load(f)
		except Exception:
			pass
	return {}

def config_salvar(pasta, dados):
	caminho = os.path.join(pasta, ".versaogit")
	try:
		with open(caminho, "w") as f:
			json.dump(dados, f)
		# Garante que está no .gitignore
		gi = os.path.join(pasta, ".gitignore")
		if os.path.exists(gi):
			with open(gi) as f:
				conteudo = f.read()
			if ".versaogit" not in conteudo:
				with open(gi, "a") as f:
					f.write("\n.versaogit\n")
	except Exception:
		pass

def configurar_github(pasta, nome_fonte):
	"""Pede código de acesso, cria repo no GitHub. Retorna True se ok."""
	SVC, ACC = "GlyphsGit", "github-token"
	token = keychain_ler(SVC, ACC)

	if not token:
		token = pedir_texto(
			"Conectar ao GitHub",
			"Para enviar para a equipe precisamos de um código de acesso do GitHub — só pedimos uma vez.\n\n"
			"Como obter:\n"
			"1. Acesse github.com e entre na sua conta\n"
			"2. Clique na sua foto → Settings\n"
			"3. Vá em Developer settings → Personal access tokens → Tokens (classic)\n"
			"4. Clique em Generate new token (classic)\n"
			"5. Marque a opção repo e clique Generate\n"
			"6. Copie o código e cole aqui:",
			"ghp_...",
			oculto=True
		)
		if not token:
			return False

		dados_usuario, erro = github(token, "GET", "/user")
		if erro:
			alerta("Código inválido", "Não foi possível verificar o código. Verifique se copiou corretamente e tente de novo.")
			return False
		keychain_salvar(SVC, ACC, token)
	else:
		dados_usuario, erro = github(token, "GET", "/user")
		if erro:
			alerta("Acesso expirado", "O código de acesso guardado não funciona mais.\nVá ao GitHub e gere um novo.")
			subprocess.run(["security", "delete-generic-password", "-s", SVC, "-a", ACC], capture_output=True)
			return False

	usuario = dados_usuario["login"]
	nome_repo = nome_fonte.lower().replace(" ", "-")

	# Cria repositório privado automaticamente
	repo, erro = github(token, "POST", "/user/repos", {
		"name": nome_repo,
		"private": True,
		"auto_init": False,
		"description": f"Fonte tipográfica {nome_fonte}",
	})

	if erro:
		if "already exists" in str(erro).lower():
			# Repo já existe, tenta conectar mesmo assim
			clone_url = f"https://github.com/{usuario}/{nome_repo}.git"
		else:
			alerta("Não foi possível criar o espaço online", f"{erro}")
			return False
	else:
		clone_url = repo["clone_url"]

	git(["remote", "add", "origin", clone_url], pasta)
	return True

# ── fluxo principal ──────────────────────────────────────────────────────────

try:
	fonte = Glyphs.font
	if not fonte or not fonte.filepath:
		alerta("Fonte não encontrada", "Abra e salve seu arquivo de fonte antes de salvar uma versão.")
		raise SystemExit

	pasta = os.path.dirname(str(fonte.filepath))
	nome  = os.path.basename(str(fonte.filepath)).replace(".glyphs", "")

	# 1. Garante que o histórico local existe
	tem_historico = git(["rev-parse", "--is-inside-work-tree"], pasta).returncode == 0
	if not tem_historico:
		git(["init"], pasta)
		git(["checkout", "-b", "main"], pasta)
		gitignore = "# macOS\n.DS_Store\n._*\n\n# Glyphs backups\n*.glyphs~\n*.glyphx\nBackup/\n\n# Binários\n*.otf\n*.ttf\n*.woff\n*.woff2\n\n.versaogit\n"
		with open(os.path.join(pasta, ".gitignore"), "w", encoding="utf-8") as f:
			f.write(gitignore)
		readme = (
			f"# {nome}\n\n"
			"Fonte tipográfica com controle de versão pelo plugin **Versão Git** para Glyphs.\n\n"
			"---\n\n"
			"## Como colaborar\n\n"
			"1. Instale o plugin: [github.com/h-ibaldo/versao-git-glyphs](https://github.com/h-ibaldo/versao-git-glyphs)\n"
			"2. No Glyphs: **Script → Versao Git → 👥 Entrar em projeto da equipe**\n"
			"3. Cole o endereço deste repositório quando solicitado\n\n"
			"## Fluxo de trabalho\n\n"
			"| Quando | O que fazer |\n"
			"|--------|-------------|\n"
			"| Antes de começar | 🔄 Buscar versão da equipe |\n"
			"| Ao terminar | 💾 Salvar minha versão |\n"
			"| Para ver o histórico | 📋 Ver histórico |\n\n"
			"## Regras\n\n"
			"- Sempre buscar antes de começar\n"
			"- Descrever o que foi feito ao salvar\n"
		)
		with open(os.path.join(pasta, "README.md"), "w", encoding="utf-8") as f:
			f.write(readme)

	# 2. Pede descrição do trabalho
	descricao = pedir_texto(
		"💾 Salvar versão",
		"O que você fez nessa sessão?",
		"ex: Ajustei as curvas do S bold, corrigi espaçamento do A"
	)
	if descricao is None:
		raise SystemExit
	if not descricao:
		alerta("Descrição necessária", "Escreva o que você fez para identificar essa versão no futuro.")
		raise SystemExit

	# 3. Salva o arquivo e registra a versão (staged só da fonte e arquivos do projeto)
	fonte.save()
	git(["add", "--", str(fonte.filepath)], pasta)
	for extra in (".gitignore", "README.md"):
		p = os.path.join(pasta, extra)
		if os.path.exists(p):
			git(["add", "--", p], pasta)
	r = git(["commit", "-m", descricao], pasta)

	nada_mudou = r.returncode != 0 and "nothing to commit" in (r.stdout + r.stderr).lower()
	if nada_mudou:
		alerta("Nenhuma mudança", "Não há nada novo desde a última versão salva.")
		raise SystemExit

	if r.returncode != 0:
		alerta("Algo deu errado", "Não foi possível salvar a versão. Tente novamente.")
		raise SystemExit

	# 4. Envia para a equipe (se já conectado)
	tem_remoto = bool(git(["remote"], pasta).stdout.strip())

	if tem_remoto:
		envio = git(["push", "-u", "origin", "main"], pasta)
		if envio.returncode != 0:
			envio = git(["push", "-u", "origin", "master"], pasta)
		if envio.returncode == 0:
			alerta("✅ Versão salva!", f'"{descricao}"\n\nSua versão foi salva e enviada para a equipe.')
		else:
			saida = (envio.stdout + envio.stderr).lower()
			if "non-fast-forward" in saida or "rejected" in saida:
				alerta(
					"✅ Versão salva localmente",
					f'"{descricao}"\n\n'
					"Sua versão foi salva, mas a equipe tem atualizações que você ainda não tem.\n\n"
					"Use  🔄 Buscar versão da equipe  primeiro e depois salve novamente."
				)
			else:
				alerta(
					"✅ Versão salva localmente",
					f'"{descricao}"\n\n'
					"Sua versão foi salva, mas não foi possível enviar agora.\n"
					"Verifique sua conexão e tente novamente."
				)
	else:
		# Verifica preferência de compartilhamento
		config = config_ler(pasta)
		nao_perguntar = config.get("nao_perguntar_equipe", False)

		if not nao_perguntar:
			a = NSAlert.alloc().init()
			a.setMessageText_("✅ Versão salva!")
			a.setInformativeText_(f'"{descricao}"\n\nQuer que a equipe também receba essa versão?\n(Isso conecta ao GitHub — só pedimos uma vez)')
			a.addButtonWithTitle_("Sim, enviar para a equipe")
			a.addButtonWithTitle_("Não agora")
			a.addButtonWithTitle_("Nunca perguntar")
			resp = a.runModal()

			if resp == NSAlertFirstButtonReturn:  # Sim
				ok = configurar_github(pasta, nome)
				if ok:
					envio = git(["push", "-u", "origin", "main"], pasta)
					if envio.returncode != 0:
						envio = git(["push", "-u", "origin", "master"], pasta)
					if envio.returncode == 0:
						url_repo = git(["remote", "get-url", "origin"], pasta).stdout.strip()
						alerta(
							"✅ Projeto criado e enviado!",
							f'"{descricao}"\n\n'
							f'Sua fonte agora está no GitHub. Para que a equipe entre no projeto, '
							f'compartilhe este endereço:\n\n{url_repo}\n\n'
							f'(Eles usam Script → Versao Git → 👥 Entrar em projeto da equipe)'
						)
					else:
						alerta("Versão salva, envio pendente", "Versão salva com sucesso. Tente enviar para a equipe mais tarde.")
			elif resp == 1002:  # Nunca perguntar
				config["nao_perguntar_equipe"] = True
				config_salvar(pasta, config)
		else:
			alerta("✅ Versão salva!", f'"{descricao}"')

except SystemExit:
	pass
except Exception:
	alerta("Algo deu errado", traceback.format_exc())
