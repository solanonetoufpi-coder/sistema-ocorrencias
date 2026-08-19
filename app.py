# -*- coding: utf-8 -*-

from flask import Flask, render_template, request, redirect, url_for, flash
from datetime import datetime
from dotenv import load_dotenv
from supabase import create_client
import os


# ============================================================
# CONFIGURAÇÃO
# ============================================================

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError(
        "SUPABASE_URL ou SUPABASE_KEY não encontrada no arquivo .env"
    )

supabase = create_client(
    SUPABASE_URL,
    SUPABASE_KEY
)

app = Flask(__name__)

app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY",
    "troque-esta-chave-em-producao"
)


# ============================================================
# TIPOS DE OCORRÊNCIA
# ============================================================

TIPOS = [
    "Indisciplina",
    "Atraso",
    "Uso inadequado do celular",
    "Ausencia",
    "Conflito entre alunos",
    "Descumprimento de atividade",
    "Desrespeito",
    "Dano ao patrimonio",
    "Outros"
]


# ============================================================
# TURMAS
# ============================================================

def buscar_turmas():

    resultado = (
        supabase
        .table("turmas")
        .select("*")
        .order("nome")
        .execute()
    )

    return resultado.data or []


# ============================================================
# ALUNOS DE UMA TURMA
# ============================================================

def alunos_da_turma(turma):

    resultado_turma = (
        supabase
        .table("turmas")
        .select("id")
        .eq("nome", turma)
        .limit(1)
        .execute()
    )

    if not resultado_turma.data:
        return []

    turma_id = resultado_turma.data[0]["id"]

    resultado_alunos = (
        supabase
        .table("alunos")
        .select("*")
        .eq("turma_id", turma_id)
        .order("nome")
        .execute()
    )

    alunos = resultado_alunos.data or []

    # --------------------------------------------------------
    # Conta ocorrências de cada aluno
    # --------------------------------------------------------

    resultado_ocorrencias = (
        supabase
        .table("ocorrencias")
        .select("aluno,turma")
        .eq("turma", turma)
        .execute()
    )

    ocorrencias = resultado_ocorrencias.data or []

    contagem = {}

    for ocorrencia in ocorrencias:

        nome = ocorrencia.get("aluno")

        if nome:
            contagem[nome] = contagem.get(nome, 0) + 1

    for aluno in alunos:

        aluno["quantidade"] = contagem.get(
            aluno["nome"],
            0
        )

    return alunos


# ============================================================
# OCORRÊNCIAS DE UM ALUNO
# ============================================================

def ocorrencias_do_aluno(aluno, turma):

    resultado = (
        supabase
        .table("ocorrencias")
        .select("*")
        .eq("aluno", aluno)
        .eq("turma", turma)
        .order("id", desc=True)
        .execute()
    )

    return resultado.data or []


# ============================================================
# PÁGINA INICIAL
# ============================================================

@app.route("/")
def index():

    try:

        lista_turmas = buscar_turmas()

        return render_template(
            "index.html",
            turmas=lista_turmas
        )

    except Exception as e:

        print(
            "ERRO AO BUSCAR TURMAS:",
            e
        )

        flash(
            "Não foi possível carregar as turmas.",
            "danger"
        )

        return render_template(
            "index.html",
            turmas=[]
        )


# ============================================================
# ALUNOS
# ============================================================

@app.route("/alunos")
def alunos():

    turma = request.args.get(
        "turma",
        ""
    ).strip()

    lista_alunos = []

    if turma:

        try:

            lista_alunos = alunos_da_turma(
                turma
            )

        except Exception as e:

            print(
                "ERRO AO BUSCAR ALUNOS:",
                e
            )

            flash(
                "Não foi possível carregar os alunos.",
                "danger"
            )

    return render_template(
        "alunos.html",
        turma=turma,
        alunos=lista_alunos
    )


# ============================================================
# REGISTRAR OCORRÊNCIA
# ============================================================

@app.route("/ocorrencia", methods=["GET", "POST"])
def ocorrencia():

    aluno = request.args.get(
        "aluno",
        ""
    ).strip()

    turma = request.args.get(
        "turma",
        ""
    ).strip()

    if request.method == "POST":

        aluno = request.form.get(
            "aluno",
            ""
        ).strip()

        turma = request.form.get(
            "turma",
            ""
        ).strip()

        tipo = request.form.get(
            "tipo",
            ""
        ).strip()

        descricao = request.form.get(
            "descricao",
            ""
        ).strip()

        responsavel = request.form.get(
            "responsavel",
            ""
        ).strip()

        if not all([
            aluno,
            turma,
            tipo,
            descricao,
            responsavel
        ]):

            flash(
                "Preencha todos os campos obrigatórios.",
                "warning"
            )

            return redirect(
                url_for(
                    "ocorrencia",
                    aluno=aluno,
                    turma=turma
                )
            )

        agora = datetime.now()

        dados = {
            "aluno": aluno,
            "turma": turma,
            "tipo": tipo,
            "descricao": descricao,
            "data": agora.strftime("%d/%m/%Y"),
            "horario": agora.strftime("%H:%M"),
            "responsavel": responsavel
        }

        try:

            (
                supabase
                .table("ocorrencias")
                .insert(dados)
                .execute()
            )

            flash(
                "Ocorrência registrada com sucesso!",
                "success"
            )

            return redirect(
                url_for(
                    "alunos",
                    turma=turma
                )
            )

        except Exception as e:

            print(
                "ERRO AO REGISTRAR OCORRÊNCIA:",
                e
            )

            flash(
                "Erro ao registrar a ocorrência.",
                "danger"
            )

            return redirect(
                url_for(
                    "ocorrencia",
                    aluno=aluno,
                    turma=turma
                )
            )

    anteriores = []

    if aluno:

        try:

            anteriores = ocorrencias_do_aluno(
                aluno,
                turma
            )

        except Exception as e:

            print(
                "ERRO AO BUSCAR OCORRÊNCIAS:",
                e
            )

    return render_template(
        "ocorrencia.html",
        aluno=aluno,
        turma=turma,
        anteriores=anteriores,
        tipos=TIPOS
    )


# ============================================================
# HISTÓRICO
# ============================================================

@app.route("/historico")
def historico():

    pesquisa = request.args.get(
        "pesquisa",
        ""
    ).strip()

    turma_filtro = request.args.get(
        "turma",
        ""
    ).strip()

    data_inicial = request.args.get(
        "data_inicial",
        ""
    ).strip()

    data_final = request.args.get(
        "data_final",
        ""
    ).strip()

    try:

        pagina = int(
            request.args.get(
                "pagina",
                1
            )
        )

    except (ValueError, TypeError):

        pagina = 1

    if pagina < 1:
        pagina = 1

    POR_PAGINA = 50

    try:

        # ----------------------------------------------------
        # BUSCAR TURMAS
        # ----------------------------------------------------

        lista_turmas = buscar_turmas()

        # ----------------------------------------------------
        # CONSULTAR OCORRÊNCIAS
        # ----------------------------------------------------

        consulta = (
            supabase
            .table("ocorrencias")
            .select("*")
        )

        # ----------------------------------------------------
        # FILTRO POR NOME DO ALUNO
        # ----------------------------------------------------

        if pesquisa:

            consulta = consulta.ilike(
                "aluno",
                "%" + pesquisa + "%"
            )

        # ----------------------------------------------------
        # FILTRO POR TURMA
        # ----------------------------------------------------

        if turma_filtro:

            consulta = consulta.eq(
                "turma",
                turma_filtro
            )

        # ----------------------------------------------------
        # BUSCAR RESULTADOS
        # ----------------------------------------------------

        resultado = (
            consulta
            .order(
                "id",
                desc=True
            )
            .execute()
        )

        todas_ocorrencias = (
            resultado.data or []
        )

        # ----------------------------------------------------
        # FILTRO POR DATA
        # ----------------------------------------------------

        inicio = None
        fim = None

        if data_inicial:

            try:

                inicio = datetime.strptime(
                    data_inicial,
                    "%Y-%m-%d"
                ).date()

            except ValueError:

                inicio = None

        if data_final:

            try:

                fim = datetime.strptime(
                    data_final,
                    "%Y-%m-%d"
                ).date()

            except ValueError:

                fim = None

        if inicio or fim:

            filtradas = []

            for ocorrencia_item in todas_ocorrencias:

                texto_data = ocorrencia_item.get(
                    "data",
                    ""
                )

                try:

                    data_ocorrencia = datetime.strptime(
                        texto_data,
                        "%d/%m/%Y"
                    ).date()

                except (
                    ValueError,
                    TypeError
                ):

                    continue

                if inicio and data_ocorrencia < inicio:
                    continue

                if fim and data_ocorrencia > fim:
                    continue

                filtradas.append(
                    ocorrencia_item
                )

            todas_ocorrencias = filtradas

        # ----------------------------------------------------
        # TOTAL DE REGISTROS
        # ----------------------------------------------------

        total = len(
            todas_ocorrencias
        )

        # ----------------------------------------------------
        # TOTAL DE PÁGINAS
        # ----------------------------------------------------

        total_paginas = max(
            1,
            (
                total
                + POR_PAGINA
                - 1
            )
            // POR_PAGINA
        )

        if pagina > total_paginas:
            pagina = total_paginas

        # ----------------------------------------------------
        # SEPARAR REGISTROS DA PÁGINA
        # ----------------------------------------------------

        inicio_pagina = (
            (pagina - 1)
            * POR_PAGINA
        )

        fim_pagina = (
            inicio_pagina
            + POR_PAGINA
        )

        ocorrencias = todas_ocorrencias[
            inicio_pagina:fim_pagina
        ]

    except Exception as e:

        print(
            "ERRO AO BUSCAR HISTÓRICO:",
            e
        )

        ocorrencias = []
        lista_turmas = []
        total = 0
        pagina = 1
        total_paginas = 1

        flash(
            "Não foi possível carregar o histórico.",
            "danger"
        )

    return render_template(
        "historico.html",
        ocorrencias=ocorrencias,
        pesquisa=pesquisa,
        turma_filtro=turma_filtro,
        data_inicial=data_inicial,
        data_final=data_final,
        pagina=pagina,
        total_paginas=total_paginas,
        total=total,
        turmas=lista_turmas
    )


# ============================================================
# EXCLUIR OCORRÊNCIA INDIVIDUAL
# ============================================================

@app.post("/historico/<int:id>/excluir")
def excluir_ocorrencia(id):

    try:

        # ----------------------------------------------------
        # LOCALIZAR A OCORRÊNCIA
        # ----------------------------------------------------

        resultado = (
            supabase
            .table("ocorrencias")
            .select("id,aluno")
            .eq("id", id)
            .limit(1)
            .execute()
        )

        if not resultado.data:

            flash(
                "Ocorrência não encontrada.",
                "warning"
            )

            return redirect(
                url_for("historico")
            )

        aluno = resultado.data[0].get(
            "aluno",
            ""
        )

        # ----------------------------------------------------
        # EXCLUIR SOMENTE ESTA OCORRÊNCIA
        # ----------------------------------------------------

        (
            supabase
            .table("ocorrencias")
            .delete()
            .eq("id", id)
            .execute()
        )

        flash(
            f"Ocorrência de {aluno} excluída com sucesso.",
            "success"
        )

    except Exception as e:

        print(
            "ERRO AO EXCLUIR OCORRÊNCIA:",
            e
        )

        flash(
            "Não foi possível excluir a ocorrência.",
            "danger"
        )

    return redirect(
        url_for("historico")
    )


# ============================================================
# GERENCIAR
# ============================================================

@app.route("/gerenciar")
def gerenciar():

    try:

        lista_turmas = buscar_turmas()

        dados = []

        for turma in lista_turmas:

            resultado = (
                supabase
                .table("alunos")
                .select("*")
                .eq(
                    "turma_id",
                    turma["id"]
                )
                .order("nome")
                .execute()
            )

            lista_alunos = (
                resultado.data or []
            )

            dados.append(
                (
                    turma,
                    lista_alunos
                )
            )

    except Exception as e:

        print(
            "ERRO AO CARREGAR GERENCIAMENTO:",
            e
        )

        dados = []

        flash(
            "Não foi possível carregar os dados.",
            "danger"
        )

    return render_template(
        "gerenciar.html",
        dados=dados
    )


# ============================================================
# CRIAR TURMA
# ============================================================

@app.post("/gerenciar/turma")
def criar_turma():

    nome = request.form.get(
        "nome",
        ""
    ).strip()

    if not nome:

        flash(
            "Informe o nome da turma.",
            "warning"
        )

        return redirect(
            url_for("gerenciar")
        )

    try:

        (
            supabase
            .table("turmas")
            .insert({
                "nome": nome
            })
            .execute()
        )

        flash(
            "Turma criada com sucesso.",
            "success"
        )

    except Exception as e:

        print(
            "ERRO AO CRIAR TURMA:",
            e
        )

        if "duplicate" in str(e).lower():

            flash(
                "Esta turma já existe.",
                "warning"
            )

        else:

            flash(
                "Não foi possível criar a turma.",
                "danger"
            )

    return redirect(
        url_for("gerenciar")
    )


# ============================================================
# CRIAR ALUNO
# ============================================================

@app.post("/gerenciar/aluno")
def criar_aluno():

    nome = request.form.get(
        "nome",
        ""
    ).strip()

    turma_id = request.form.get(
        "turma_id"
    )

    if not nome or not turma_id:

        flash(
            "Informe o nome do aluno e a turma.",
            "warning"
        )

        return redirect(
            url_for("gerenciar")
        )

    try:

        (
            supabase
            .table("alunos")
            .insert({
                "nome": nome,
                "turma_id": int(turma_id)
            })
            .execute()
        )

        flash(
            "Aluno adicionado com sucesso.",
            "success"
        )

    except Exception as e:

        print(
            "ERRO AO CRIAR ALUNO:",
            e
        )

        if "duplicate" in str(e).lower():

            flash(
                "Este aluno já está cadastrado nesta turma.",
                "warning"
            )

        else:

            flash(
                "Não foi possível adicionar o aluno.",
                "danger"
            )

    return redirect(
        url_for("gerenciar")
    )


# ============================================================
# EXCLUIR TURMA
# ============================================================

@app.post("/gerenciar/turma/<int:id>/excluir")
def excluir_turma(id):

    try:

        resultado = (
            supabase
            .table("turmas")
            .select("nome")
            .eq("id", id)
            .limit(1)
            .execute()
        )

        if resultado.data:

            nome_turma = resultado.data[0]["nome"]

            (
                supabase
                .table("alunos")
                .delete()
                .eq("turma_id", id)
                .execute()
            )

            (
                supabase
                .table("turmas")
                .delete()
                .eq("id", id)
                .execute()
            )

            flash(
                f"Turma {nome_turma} excluída. "
                "O histórico foi mantido.",
                "success"
            )

    except Exception as e:

        print(
            "ERRO AO EXCLUIR TURMA:",
            e
        )

        flash(
            "Não foi possível excluir a turma.",
            "danger"
        )

    return redirect(
        url_for("gerenciar")
    )


# ============================================================
# EXCLUIR ALUNO
# ============================================================

@app.post("/gerenciar/aluno/<int:id>/excluir")
def excluir_aluno(id):

    try:

        (
            supabase
            .table("alunos")
            .delete()
            .eq("id", id)
            .execute()
        )

        flash(
            "Aluno retirado da turma. "
            "O histórico foi mantido.",
            "success"
        )

    except Exception as e:

        print(
            "ERRO AO EXCLUIR ALUNO:",
            e
        )

        flash(
            "Não foi possível excluir o aluno.",
            "danger"
        )

    return redirect(
        url_for("gerenciar")
    )


# ============================================================
# EXECUÇÃO
# ============================================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(
            os.environ.get(
                "PORT",
                5000
            )
        ),
        debug=True
    )
