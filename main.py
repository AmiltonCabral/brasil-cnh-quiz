import json
import os
import random
import sys
import textwrap

try:
    import questionary
    from questionary import Style
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.key_binding import merge_key_bindings
    from prompt_toolkit.keys import Keys
except ImportError:
    print("Erro: 'questionary' ou 'prompt_toolkit' não está instalado.")
    print("Execute: pip install questionary")
    sys.exit(1)

try:
    from rich import box
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text
except ImportError:
    print("Erro: A biblioteca 'rich' não está instalada.")
    print("Execute o comando: pip install rich")
    sys.exit(1)

ARQUIVO_QUESTOES = "questoes.json"
ARQUIVO_PROGRESSO = "progresso.json"
LARGURA_MAX_PERGUNTA = 120

console = Console()


def limpar_tela():
    console.clear()


QUESTIONARY_STYLE = Style(
    [
        ("qmark", "fg:cyan bold"),
        ("question", "bold"),
        ("answer", "fg:green bold"),
        ("pointer", "fg:cyan bold"),
        ("highlighted", "fg:cyan bold"),
        ("selected", "fg:green"),
        ("separator", "#666666"),
        ("instruction", "#666666"),
    ]
)

# Instrução de teclado fica no painel do modo treino (não na linha do questionary).
INSTRUCAO_TECLAS_HEADER = "(↑/↓ · Enter confirmar · Esc → menu principal)"
# Caractere invisível para não mostrar o "(Use arrow keys)" padrão do questionary.
_QUESTIONARY_SEM_INSTRUCAO_VISIVEL = "\u200b"


def select_resposta_com_esc_voltar(mensagem, choices):
    """Igual ao questionary.select, mas Esc encerra o prompt com None (volta ao menu)."""
    q = questionary.select(
        mensagem,
        choices=choices,
        style=QUESTIONARY_STYLE,
        instruction=_QUESTIONARY_SEM_INSTRUCAO_VISIVEL,
    )
    esc_menu = KeyBindings()

    @esc_menu.add(Keys.Escape, eager=True)
    def _voltar_ao_menu(event):
        event.app.exit(result=None)

    q.application.key_bindings = merge_key_bindings(
        [esc_menu, q.application.key_bindings]
    )
    return q.ask(patch_stdout=True)


def formatar_pergunta_para_exibicao(questao, largura=LARGURA_MAX_PERGUNTA):
    """Quebra o enunciado em linhas de até `largura` caracteres para leitura no terminal."""
    dificuldade = questao.get("dificuldade", "?")
    texto = " ".join((questao.get("pergunta") or "").split())
    prefix = f"[{dificuldade}] "
    if len(prefix + texto) <= largura:
        bloco = prefix + texto
    else:
        bloco = textwrap.fill(
            texto,
            width=largura,
            initial_indent=prefix,
            subsequent_indent=" " * (len(prefix) + 2),
            break_long_words=True,
            break_on_hyphens=True,
        )
    if questao.get("codigo_placa"):
        linha_placa = f"Código da placa: {questao['codigo_placa']}"
        if len(linha_placa) > largura:
            linha_placa = textwrap.fill(
                linha_placa,
                width=largura,
                break_long_words=True,
                break_on_hyphens=True,
            )
        bloco = f"{bloco}\n{linha_placa}"
    return bloco


def painel_modo_treino():
    console.print(
        Panel(
            "[bold green]Modo treino[/bold green]  [dim]— próxima questão em seguida · progresso salvo a cada resposta[/dim]\n"
            f"[yellow]{INSTRUCAO_TECLAS_HEADER}[/yellow]\n"
            "[dim]Ctrl+C também encerra o treino[/dim]",
            border_style="green",
            box=box.ROUNDED,
        )
    )


def carregar_dados():
    if not os.path.exists(ARQUIVO_QUESTOES):
        console.print(f"[red]Erro:[/red] Arquivo [bold]{ARQUIVO_QUESTOES}[/bold] não encontrado.")
        sys.exit(1)

    with open(ARQUIVO_QUESTOES, "r", encoding="utf-8") as f:
        questoes = json.load(f)

    if os.path.exists(ARQUIVO_PROGRESSO):
        with open(ARQUIVO_PROGRESSO, "r", encoding="utf-8") as f:
            progresso = json.load(f)
    else:
        progresso = {}

    return questoes, progresso


def salvar_progresso(progresso):
    with open(ARQUIVO_PROGRESSO, "w", encoding="utf-8") as f:
        json.dump(progresso, f, indent=4, ensure_ascii=False)


def escolher_questao(questoes, progresso):
    pesos = []

    for q in questoes:
        qid = str(q["id"])
        if qid not in progresso:
            pesos.append(100)
        elif not progresso[qid]["ultima_correta"]:
            pesos.append(30)
        else:
            pesos.append(5)

    return random.choices(questoes, weights=pesos, k=1)[0]


def mostrar_banner():
    titulo = Text()
    titulo.append("🚗 ", style="bold white")
    titulo.append("Carteira Quiz", style="bold cyan")
    titulo.append(" — CNH", style="dim")

    subtitulo = (
        "[dim]↑/↓ navegar · Enter confirmar · No treino: Esc → menu · Ctrl+C encerra o treino[/dim]"
    )

    painel = Panel.fit(
        f"{titulo}\n{subtitulo}",
        border_style="cyan",
        box=box.ROUNDED,
        padding=(0, 2),
    )
    console.print(painel)
    console.print()


def agregar_stats(progresso):
    vistos = len(progresso)
    tentativas = acertos = erros = 0
    for p in progresso.values():
        tentativas += p.get("tentativas", 0)
        acertos += p.get("acertos", 0)
        erros += p.get("erros", 0)
    taxa = (acertos / tentativas * 100) if tentativas else 0.0
    return vistos, tentativas, acertos, erros, taxa


def mostrar_status(questoes, progresso):
    limpar_tela()
    total_banco = len(questoes)
    vistos, tentativas, acertos, erros, taxa = agregar_stats(progresso)
    nunca_vistas = total_banco - vistos

    t = Table(
        title="📊 Status do treino",
        box=box.ROUNDED,
        border_style="cyan",
        show_header=True,
        header_style="bold cyan",
    )
    t.add_column("Métrica", style="white")
    t.add_column("Valor", justify="right", style="green")

    t.add_row("Questões no banco", str(total_banco))
    t.add_row("Questões já vistas", str(vistos))
    t.add_row("Ainda não vistas", str(nunca_vistas))
    t.add_row("Total de tentativas", str(tentativas))
    t.add_row("Acertos (total)", str(acertos))
    t.add_row("Erros (total)", str(erros))
    t.add_row("Taxa de acerto", f"{taxa:.1f}%")

    console.print()
    console.print(t)
    console.print()


def limpar_progresso_arquivo():
    salvar_progresso({})


def menu_principal():
    opcoes = [
        "▶️  Continuar treino",
        "🆕 Novo treino (zerar e começar)",
        "🗑️  Deletar progresso",
        "📊 Status",
        "👋 Sair",
    ]
    escolha = questionary.select(
        "O que deseja fazer?",
        choices=opcoes,
        style=QUESTIONARY_STYLE,
        use_shortcuts=False,
    ).ask()
    return escolha


def confirmar(mensagem):
    return questionary.confirm(mensagem, style=QUESTIONARY_STYLE, default=False).ask()


def loop_quiz(questoes, progresso, *, linha_extra=None):
    msg_topo = linha_extra

    try:
        while True:
            questao = escolher_questao(questoes, progresso)
            qid = str(questao["id"])

            alternativas = [questao["correta"]] + questao["incorretas"]
            random.shuffle(alternativas)

            pergunta_formatada = formatar_pergunta_para_exibicao(questao)

            limpar_tela()
            if msg_topo:
                console.print(msg_topo)
                console.print()
                msg_topo = None

            painel_modo_treino()
            console.print()

            resposta_usuario = select_resposta_com_esc_voltar(
                pergunta_formatada, alternativas
            )

            if resposta_usuario is None:
                break

            acertou = resposta_usuario == questao["correta"]

            limpar_tela()
            if acertou:
                titulo_res = "✅ [bold green]Resposta correta![/bold green]"
            else:
                titulo_res = (
                    "❌ [bold red]Resposta incorreta.[/bold red]\n"
                    f"[yellow]Alternativa correta:[/yellow] {questao['correta']}"
                )
            console.print(
                Panel(
                    f"{titulo_res}\n\n[dim]Comentário[/dim]\n{questao['comentario']}",
                    title="Resultado",
                    title_align="left",
                    border_style="green" if acertou else "red",
                    box=box.ROUNDED,
                )
            )
            console.print()

            if qid not in progresso:
                progresso[qid] = {"tentativas": 0, "acertos": 0, "erros": 0}

            progresso[qid]["tentativas"] += 1
            progresso[qid]["ultima_correta"] = acertou

            if acertou:
                progresso[qid]["acertos"] += 1
            else:
                progresso[qid]["erros"] += 1

            salvar_progresso(progresso)

            questionary.press_any_key_to_continue(
                "Pressione uma tecla para a próxima questão…",
                style=QUESTIONARY_STYLE,
            ).ask()

    except KeyboardInterrupt:
        console.print("\n[yellow]Interrompido — salvando…[/yellow]")

    limpar_tela()
    console.print("[green]💾 Progresso salvo.[/green] [dim]Voltando ao menu…[/dim]\n")


def main():
    questoes, progresso = carregar_dados()

    while True:
        limpar_tela()
        mostrar_banner()
        opcao = menu_principal()

        if opcao is None or opcao == "👋 Sair":
            limpar_tela()
            console.print("[dim]Até logo! 👋[/dim]\n")
            break

        if opcao == "📊 Status":
            mostrar_status(questoes, progresso)
            questionary.press_any_key_to_continue(
                "Pressione uma tecla para voltar ao menu…",
                style=QUESTIONARY_STYLE,
            ).ask()
            console.print()
            continue

        if opcao == "🗑️  Deletar progresso":
            limpar_tela()
            if not progresso:
                console.print("[yellow]ℹ️  Não há progresso salvo para apagar.[/yellow]\n")
            elif confirmar("Tem certeza que deseja apagar todo o progresso?"):
                limpar_progresso_arquivo()
                progresso = {}
                console.print("[green]✓ Progresso removido.[/green]\n")
            else:
                console.print("[dim]Operação cancelada.[/dim]\n")
            continue

        if opcao == "🆕 Novo treino (zerar e começar)":
            limpar_tela()
            if progresso and not confirmar(
                "Isso apaga o progresso atual e começa do zero. Confirma?"
            ):
                console.print("[dim]Cancelado.[/dim]\n")
                continue
            limpar_progresso_arquivo()
            progresso = {}
            loop_quiz(
                questoes,
                progresso,
                linha_extra="[cyan]🆕 Treino novo — boa sorte![/cyan]",
            )
            questoes, progresso = carregar_dados()
            continue

        if opcao == "▶️  Continuar treino":
            extra = None
            if not progresso:
                extra = (
                    "[yellow]ℹ️  Sem progresso ainda — iniciando como primeiro treino.[/yellow]"
                )
            loop_quiz(questoes, progresso, linha_extra=extra)
            questoes, progresso = carregar_dados()
            continue


if __name__ == "__main__":
    main()
