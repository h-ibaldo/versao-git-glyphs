#MenuTitle: 📋 Ver histórico
# encoding: utf-8
import subprocess, os, tempfile, traceback
from datetime import datetime
from AppKit import (
	NSAlert, NSScrollView, NSTextView, NSTextField, NSTextField,
	NSFont, NSView, NSAlertFirstButtonReturn, NSText,
)

_GIT_SAFE = ["-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"]

def alerta(titulo, msg):
	a = NSAlert.alloc().init()
	a.setMessageText_(titulo)
	a.setInformativeText_(str(msg))
	a.addButtonWithTitle_("OK")
	a.runModal()

def git(args, pasta):
	return subprocess.run(
		["git"] + _GIT_SAFE + args,
		cwd=pasta, capture_output=True, text=True, timeout=30,
	)

def git_bytes(args, pasta):
	return subprocess.run(
		["git"] + _GIT_SAFE + args,
		cwd=pasta, capture_output=True, timeout=30,
	)

try:
	fonte = Glyphs.font
	if not fonte or not fonte.filepath:
		alerta("Fonte não encontrada", "Abra seu arquivo de fonte para ver o histórico.")
		raise SystemExit

	pasta    = os.path.dirname(str(fonte.filepath))
	arq_nome = os.path.basename(str(fonte.filepath))

	if git(["rev-parse", "--is-inside-work-tree"], pasta).returncode != 0:
		alerta("Sem histórico ainda", 'Nenhuma versão foi salva ainda.\n\nUse "💾 Salvar minha versão" para começar.')
		raise SystemExit

	# Pega os últimos 30 commits com hash, data, autor, mensagem
	r = git(["log", "--format=%H\t%ad\t%an\t%s", "--date=format:%d/%m/%Y %H:%M", "-30"], pasta)
	if r.returncode != 0 or not r.stdout.strip():
		alerta("Sem histórico ainda", 'Nenhuma versão foi salva ainda.\n\nUse "💾 Salvar minha versão" para começar.')
		raise SystemExit

	commits = []
	linhas_exibidas = []
	for i, linha in enumerate(r.stdout.strip().splitlines(), 1):
		partes = linha.split("\t", 3)
		if len(partes) == 4:
			hash_, data, autor, msg = partes
			commits.append(hash_)
			linhas_exibidas.append(f"{i:>2}.  {data}  {autor}  —  {msg}")

	texto_lista = "\n".join(linhas_exibidas)

	# ── UI: lista + campo de número ──────────────────────────────────────────
	a = NSAlert.alloc().init()
	a.setMessageText_("📋 Versões salvas")
	a.addButtonWithTitle_("Abrir versão")
	a.addButtonWithTitle_("Fechar")

	# Container que agrupa scroll + campo
	container = NSView.alloc().initWithFrame_(((0, 0), (540, 310)))

	sv = NSScrollView.alloc().initWithFrame_(((0, 44), (540, 260)))
	sv.setHasVerticalScroller_(True)
	sv.setAutohidesScrollers_(True)
	sv.setBorderType_(2)

	tv = NSTextView.alloc().initWithFrame_(((0, 0), (540, 260)))
	tv.setString_(texto_lista)
	tv.setEditable_(False)
	tv.setFont_(NSFont.userFixedPitchFontOfSize_(11))
	sv.setDocumentView_(tv)

	rotulo = NSTextField.alloc().initWithFrame_(((0, 20), (340, 18)))
	rotulo.setStringValue_("Qual número quer abrir? (deixe em branco para só ver)")
	rotulo.setBezeled_(False)
	rotulo.setDrawsBackground_(False)
	rotulo.setEditable_(False)
	rotulo.setSelectable_(False)
	rotulo.setFont_(NSFont.systemFontOfSize_(12))

	campo = NSTextField.alloc().initWithFrame_(((0, 0), (60, 22)))
	campo.setPlaceholderString_("ex: 3")

	container.addSubview_(sv)
	container.addSubview_(rotulo)
	container.addSubview_(campo)

	a.setAccessoryView_(container)
	a.window().setInitialFirstResponder_(campo)

	resp = a.runModal()

	if resp != NSAlertFirstButtonReturn:
		raise SystemExit

	numero_str = campo.stringValue().strip()
	if not numero_str:
		raise SystemExit

	# Valida o número
	try:
		numero = int(numero_str)
		assert 1 <= numero <= len(commits)
	except Exception:
		alerta("Número inválido", f"Digite um número entre 1 e {len(commits)}.")
		raise SystemExit

	hash_escolhido = commits[numero - 1]
	info_escolhida = linhas_exibidas[numero - 1].strip()

	# Caminho relativo do arquivo dentro do repo
	repo_root = git(["rev-parse", "--show-toplevel"], pasta).stdout.strip()
	rel_path  = os.path.relpath(str(fonte.filepath), repo_root)

	# Extrai o arquivo binário daquele commit
	r2 = git_bytes(["show", f"{hash_escolhido}:{rel_path}"], pasta)
	if r2.returncode != 0 or not r2.stdout:
		alerta("Não foi possível abrir", "Esta versão não contém o arquivo da fonte, ou algo deu errado.")
		raise SystemExit

	# Salva como arquivo temporário com nome descritivo
	nome_base = arq_nome.replace(".glyphs", "")
	# Pega data e descrição para o nome do arquivo
	partes_info = linhas_exibidas[numero - 1].split("—", 1)
	data_str    = partes_info[0].strip().split()[-2].replace("/", "-") if len(partes_info) > 0 else ""
	desc_str    = partes_info[-1].strip()[:40].replace("/", "-").replace(":", "-") if len(partes_info) > 1 else ""
	nome_temp   = f"{nome_base} — {data_str} — {desc_str}.glyphs"

	pasta_temp  = tempfile.gettempdir()
	arq_temp    = os.path.join(pasta_temp, nome_temp)

	with open(arq_temp, "wb") as f:
		f.write(r2.stdout)

	Glyphs.open(arq_temp)
	alerta(
		"✅ Versão anterior aberta",
		f"Aberta como novo documento:\n{nome_temp}\n\n"
		"Este arquivo é só para consulta — copie o que precisar para a versão atual.\n"
		"Não salve por cima desta versão."
	)

except SystemExit:
	pass
except Exception:
	alerta("Algo deu errado", traceback.format_exc())
