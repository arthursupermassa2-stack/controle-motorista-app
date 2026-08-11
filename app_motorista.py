import streamlit as st
import pandas as pd
import plotly.express as px
import os
from datetime import date

st.set_page_config(page_title="Controle de Ganhos - Motorista", page_icon="🚗", layout="wide")

ARQUIVO_CSV = "ganhos_motorista.csv"

def carregar_dados():
    if os.path.exists(ARQUIVO_CSV):
        df = pd.read_csv(ARQUIVO_CSV)
        df['Data'] = pd.to_datetime(df['Data']).dt.date
        return df
    else:
        return pd.DataFrame(columns=[
            "Data", "App", "Ganhos_Brutos", "Horas_Trabalhadas",
            "Km_Rodados", "Combustivel", "Outros_Gastos",
            "Lucro_Liquido", "RS_Por_Km", "RS_Por_Hora"
        ])

def salvar_registro(novo_registro):
    df = carregar_dados()
    df_novo = pd.DataFrame([novo_registro])
    df = pd.concat([df, df_novo], ignore_index=True)
    df.to_csv(ARQUIVO_CSV, index=False)

df = carregar_dados()

st.title("🚗 Painel de Controle de Ganhos - Motorista")
st.markdown("Acompanhe o faturamento, gastos operacionais, lucro líquido e métricas de eficiência.")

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
            "Data": data_trab,
            "App": app,
            "Ganhos_Brutos": ganho_bruto,
            "Horas_Trabalhadas": horas_trab,
            "Km_Rodados": km_rodados,
            "Combustivel": combustivel,
            "Outros_Gastos": outros_gastos,
            "Lucro_Liquido": lucro_liquido,
            "RS_Por_Km": rs_por_km,
            "RS_Por_Hora": rs_por_hora
        }
        
        salvar_registro(novo_dado)
        st.sidebar.success("Lançamento salvo com sucesso!")
        st.rerun()
    else:
        st.sidebar.error("Informe pelo menos os Ganhos Brutos e a Quilometragem para calcular.")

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
    
    st.subheader("📋 Histórico de Lançamentos")
    st.dataframe(
        df.sort_values(by="Data", ascending=False),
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
    st.info("👋 Nenhum registro encontrado. Use a barra lateral à esquerda para cadastrar seu primeiro dia de trabalho!")