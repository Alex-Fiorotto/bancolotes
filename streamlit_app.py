import streamlit as st
import pandas as pd
from datetime import datetime
from supabase import create_client
import streamlit_authenticator as stauth

# ==========================
# FUNÇÃO CLASSIFICAR LOTE
# ==========================
def classificar_lote(dias):
    if dias <= 3:
        return "Lote 0 a 3 dias"
    elif dias <= 7:
        return "Lote 4 a 7 dias"
    elif dias <= 14:
        return "Lote 8 a 14 dias"
    elif dias <= 29:
        return "Lote 15 a 29 dias"
    elif dias <= 44:
        return "Lote 30 a 44 dias"
    elif dias <= 60:
        return "Lote 45 a 60 dias"
    else:
        return "Lote 60+"

# ==========================
# CONEXÃO SUPABASE
# ==========================
@st.cache_data
def get_data():
    supabase = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
    response = supabase.table("sua_tabela").select("*").execute()
    return pd.DataFrame(response.data)

# ==========================
# LOGIN
# ==========================
names = st.secrets["LOGIN_NAMES"]
usernames = st.secrets["LOGIN_USERS"]
passwords = st.secrets["LOGIN_PASSWORDS"]

hashed_passwords = stauth.Hasher(passwords).generate()

authenticator = stauth.Authenticate(
    names, usernames, hashed_passwords,
    "cookie_name", "assinatura_cookie", cookie_expiry_days=1
)

name, authentication_status, username = authenticator.login("Login", "main")

if authentication_status:
    authenticator.logout("Sair", "sidebar")
    st.sidebar.write(f"Bem-vindo, {name}!")

    st.title("📊 Análise de Ingressos por Lote de Dias de Antecedência")

    # ==========================
    # CARREGAR E FILTRAR DADOS
    # ==========================
    df = get_data()

    # Converter datas
    df["Data/Hora"] = pd.to_datetime(df["Data/Hora"], errors="coerce")
    df["Data/Hora - leitura"] = pd.to_datetime(df["Data/Hora - leitura"], errors="coerce")
    df = df.dropna(subset=["Data/Hora", "Data/Hora - leitura", "Valor Pago"])

    # Remover categorias indesejadas
    categorias_excluir = [
        "MULTICLUBES - DAY-USE",
        "EcoVip s/ Cadastro",
        "ECO LOUNGE",
        "CASA DA ÁRVORE"
    ]
    df = df[~df["Categoria"].isin(categorias_excluir)]

    # Dias de antecedência e lote
    df["dias_antecedencia"] = (df["Data/Hora - leitura"] - df["Data/Hora"]).dt.days
    df["LOTE"] = df["dias_antecedencia"].apply(classificar_lote)

    # Resumo por lote
    resumo = df.groupby("LOTE").agg(
        ACESSOS=("Valor Pago", "count"),
        RECEITA=("Valor Pago", "sum")
    ).reset_index()

    ordem_lotes = [
        "Lote 0 a 3 dias", "Lote 4 a 7 dias", "Lote 8 a 14 dias",
        "Lote 15 a 29 dias", "Lote 30 a 44 dias",
        "Lote 45 a 60 dias", "Lote 60+"
    ]
    resumo["ordem"] = resumo["LOTE"].apply(lambda x: ordem_lotes.index(x))
    resumo = resumo.sort_values("ordem").drop(columns="ordem")

    # Totais
    total_acessos = resumo["ACESSOS"].sum()
    total_receita_valor = resumo["RECEITA"].sum()

    # Percentuais
    resumo["% RECEITA"] = resumo["RECEITA"] / total_receita_valor * 100
    resumo["% RECEITA"] = resumo["% RECEITA"].apply(lambda x: f"{x:.2f}%")

    # Formatar receita
    resumo["RECEITA"] = resumo["RECEITA"].apply(lambda x: f"R$ {x:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))

    # Exibir resumo
    st.subheader("Resumo por Lote")
    st.dataframe(resumo)

    # Totais
    total_receita_str = f"R$ {total_receita_valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    st.markdown(f"**Total de acessos:** {total_acessos}")
    st.markdown(f"**Total de receita:** {total_receita_str}")

    # Dados brutos filtrados
    st.subheader("📄 Dados Brutos (após filtro)")
    st.dataframe(df)

elif authentication_status is False:
    st.error("Usuário ou senha incorretos.")
elif authentication_status is None:
    st.warning("Por favor, insira suas credenciais.")
