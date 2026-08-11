import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date
from sqlalchemy import create_engine, text

# Configuração da página
st.set_page_config(
    page_title="Controle de Ganhos - Motorista",
    page_icon="🚗",
    layout="wide"
)

# String de conexão obtida do Streamlit Secrets (ou fallback seguro)
URL_PADRAO = "postgresql://neondb_owner:npg_vw05AnhcHYUV@ep-plain-rain-aycqlanv.c-5.us-east-2.aws.neon.tech/neondb?sslmode=require"

if "DATABASE_URL" in st.secrets:
    DATABASE_URL = st.secrets["DATABASE_URL"]
else:
    DATABASE_URL = URL_PADRAO

# Conexão com o banco via SQLAlchemy
@st.cache_resource
def get_engine():
    return create_engine(DATABASE_URL)

engine = get_engine()

# Função para criar a tabela no Neon se não existir
def inicializar_banco():
    query = text("""
        CREATE TABLE IF NOT EXISTS ganhos_motorista (
            id SERIAL PRIMARY KEY,
            data DATE NOT NULL,
            app VARCHAR(50) NOT NULL,
            ganhos_brutos NUMERIC(10, 2) NOT NULL,
            horas_trabalhadas NUMERIC(5, 2) NOT NULL,
            km_rodados NUMERIC(10, 2) NOT NULL,
            combustivel NUMERIC(10, 2) NOT NULL,
            outros_gastos NUMERIC(10, 2) NOT NULL,
            lucro_liquido NUMERIC(10, 2) NOT NULL,
            rs_por_km NUMERIC(10, 2) NOT NULL,
            rs_por_hora NUMERIC(10, 2) NOT NULL
        );
    """)
    with engine.begin() as conn:
        conn.execute(query)

# Executa criação da tabela
inicializar_banco()

# Função para carregar os dados do PostgreSQL
def carregar_dados():
    query = """
        SELECT 
            data AS "Data", 
            app AS "App", 
            ganhos_brutos AS "Ganhos_Brutos", 
            horas_trabalhadas AS "Horas_Trabalhadas", 
            km_rodados AS "Km_Rodados", 
            combustivel AS "Combustivel", 
            outros_gastos AS "Outros_Gastos", 
            lucro_liquido AS "Lucro_Liquido", 
            rs_por_km AS "RS_Por_Km", 
            rs_por_hora AS "RS_Por_Hora"
        FROM ganhos_motorista 
        ORDER BY data DESC;
    """
    df = pd.read_sql_query(query, engine)
    if not df.empty:
        df['Data'] = pd.to_datetime(df['Data']).dt.date
    return df

# Função para inserir novo registro no PostgreSQL
def salvar_registro(novo_registro):
    query = text("""
        INSERT INTO ganhos_motorista (
            data, app, ganhos_brutos, horas_trabalhadas, 
            km_rodados, combustivel, outros_gastos, 
            lucro_liquido, rs_por_km, rs_por_hora
        ) VALUES (
            :data, :app, :ganhos_brutos, :horas_trabalhadas, 
            :km_rodados, :combustivel, :outros_gastos, 
            :lucro_liquido, :rs_por_km, :rs_por_hora
        );
    """)
    with engine.begin() as conn:
        conn.execute(query, novo_registro)

# Carrega os dados salvos
df = carregar_dados()

# Título Principal
st.title("🚗 Painel de Controle de Ganhos - Motorista")
st.markdown("Acompanhe o faturamento, gastos operacionais, lucro líquido e métricas de eficiência.")

# --- BARRA LATERAL: ENTRADA DE DADOS ---
st.sidebar.header("📝 Novo Registro")

with st.sidebar.form("form_registro", clear_on_submit=True):
    data_trab = st.date_input("Data do trabalho", value=date.today())
    app = st.selectbox("Aplicativo Principal / Predominante", ["Uber", "99", "InDrive", "Uber + 99", "Particular", "Outros"])
    
    col1, col2 = st.columns(2)
    with col1:
        ganho_bruto = st.number_input("Ganhos Brutos (R$)", min_value=0.0, step=10.0, format="%.2f")
        km_rodados = st.number_input("Km Rodados", min_value=0.0, step=5.0, format="%.1f")
    with col2:
        horas_trab = st.number_input("Horas Trabalhadas", min_value=0.0, step=0.5, format="%.1f")
        combustivel = st.number_input("Combustível (R$)", min_value=0.0, step=10.0, format="%.2f")
        
    outros_gastos = st.number_input("Outros Gastos (Alimentação, Lavagem, etc.) (R$)", min_value=0.0, step=5.0, format="%.2f")
    
    btn_salvar = st.form_submit_button("💾 Salvar Lançamento", use_container_width=True)

if btn_salvar:
    if ganho_bruto > 0 and km_rodados > 0:
        custos_totais = combustivel + outros_gastos
        lucro_liquido = ganho_bruto - custos_totais
        rs_por_km = lucro_liquido / km_rodados if km_rodados > 0 else 0
        rs_por_hora = lucro_liquido / horas_trab if horas_trab > 0 else 0
        
        novo_dado = {
            "data": data_trab,
            "app": app,
            "ganhos_brutos": ganho_bruto,
            "horas_trabalhadas": horas_trab,
            "km_rodados": km_rodados,
            "combustivel": combustivel,
            "outros_gastos": outros_gastos,
            "lucro_liquido": lucro_liquido,
            "rs_por_km": rs_por_km,
            "rs_por_hora": rs_por_hora
        }
        
        salvar_registro(novo_dado)
        st.sidebar.success("Lançamento salvo com sucesso no banco de dados!")
        st.rerun()
    else:
        st.sidebar.error("Informe pelo menos os Ganhos Brutos e a Quilometragem para calcular.")

# --- ÁREA PRINCIPAL: DASHBOARD & INDICADORES ---
if not df.empty:
    st.subheader("📊 Resumo do Período")
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    tot_bruto = df["Ganhos_Brutos"].sum()
    tot_custos = df["Combustivel"].sum() + df["Outros_Gastos"].sum()
    tot_lucro = df["Lucro_Liquido"].sum()
    tot_km = df["Km_Rodados"].sum()
    tot_horas = df["Horas_Trabalhadas"].sum()
    
    media_rs_km = tot_lucro / tot_km if tot_km > 0 else 0
    media_rs_hora = tot_lucro / tot_horas if tot_horas > 0 else 0
    
    col1.metric("Bruto Acumulado", f"R$ {tot_bruto:,.2f}")
    col2.metric("Custos Totais", f"R$ {tot_custos:,.2f}")
    col3.metric("Lucro Líquido", f"R$ {tot_lucro:,.2f}")
    col4.metric("Média R$/Km", f"R$ {media_rs_km:.2f}")
    col5.metric("Média R$/Hora", f"R$ {media_rs_hora:.2f}")
    
    st.divider()
    
    # Gráficos
    st.subheader("📈 Análise de Desempenho")
    tab1, tab2 = st.tabs(["Evolução Financeira", "Desempenho por App"])
    
    df_sorted = df.sort_values(by="Data")
    
    with tab1:
        fig_evolucao = px.line(
            df_sorted,
            x="Data",
            y=["Ganhos_Brutos", "Lucro_Liquido", "Combustivel"],
            labels={"value": "Valor (R$)", "variable": "Indicador", "Data": "Data"},
            title="Evolução Financeira Diária",
            markers=True
        )
        st.plotly_chart(fig_evolucao, use_container_width=True)
        
    with tab2:
        df_app = df.groupby("App")[["Ganhos_Brutos", "Lucro_Liquido"]].sum().reset_index()
        fig_app = px.bar(
            df_app,
            x="App",
            y=["Ganhos_Brutos", "Lucro_Liquido"],
            barmode="group",
            labels={"value": "Total (R$)", "variable": "Métrica"},
            title="Faturamento e Lucro por Aplicativo"
        )
        st.plotly_chart(fig_app, use_container_width=True)
        
    st.divider()
    
    # Tabela de Histórico
    st.subheader("📋 Histórico de Lançamentos")
    st.dataframe(
        df,
        column_config={
            "Ganhos_Brutos": st.column_config.NumberColumn("Bruto (R$)", format="R$ %.2f"),
            "Combustivel": st.column_config.NumberColumn("Combustível (R$)", format="R$ %.2f"),
            "Outros_Gastos": st.column_config.NumberColumn("Outros Gastos (R$)", format="R$ %.2f"),
            "Lucro_Liquido": st.column_config.NumberColumn("Lucro Líquido (R$)", format="R$ %.2f"),
            "RS_Por_Km": st.column_config.NumberColumn("R$ / Km", format="R$ %.2f"),
            "RS_Por_Hora": st.column_config.NumberColumn("R$ / Hora", format="R$ %.2f"),
        },
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("👋 Nenhum registro encontrado no banco de dados. Use a barra lateral para cadastrar seu primeiro dia!")
