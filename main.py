import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from scipy import stats


# ---------------------------------------------------------
# 데이터 전처리 (실제 코드의 df 및 컬럼명에 맞게 수정해 주세요)
# ---------------------------------------------------------
df_clean = df.dropna(subset=['PM10', '풍속', '온도']).copy()
df_clean['월'] = pd.to_datetime(df_clean['날짜']).dt.month
df_clean['시기'] = df_clean['월'].apply(
    lambda m: '1~2월 (겨울)' if m in [1, 2] else ('8~9월 (여름)' if m in [8, 9] else '기타')
)


st.subheader("2. 탐구 질문과 연결된 그래프")
st.caption(f"분석에 사용된 관측 행: {len(df_clean)} / {len(df)}행 (PM10·풍속·온도 중 하나라도 값이 없는 행은 그래프에서 제외)")


col1, col2 = st.columns(2)


# =========================================================
# 1. 풍속과 PM10 농도의 관계 (산점도 + 추세선 + 상관계수)
# =========================================================
with col1:
    r_wind, p_wind = stats.pearsonr(df_clean['풍속'], df_clean['PM10'])
    slope, intercept, _, _, _ = stats.linregress(df_clean['풍속'], df_clean['PM10'])
    x_range = np.linspace(df_clean['풍속'].min(), df_clean['풍속'].max(), 100)


    fig_wind = go.Figure()
    
    # 실제 관측값 점
    fig_wind.add_trace(go.Scatter(
        x=df_clean['풍속'], y=df_clean['PM10'],
        mode='markers', name='실제 관측값',
        marker=dict(color='#3182CE', size=8, opacity=0.8)
    ))
    
    # 선형회귀 추세선
    fig_wind.add_trace(go.Scatter(
        x=x_range, y=slope * x_range + intercept,
        mode='lines', name='선형회귀 추세선',
        line=dict(color='#90CDF4', width=2)
    ))


    # 상관계수(r) 및 p-value 표시 박스
    fig_wind.add_annotation(
        xref="paper", yref="paper",
        x=0.95, y=0.95,
        text=f"<b>상관계수 (r) = {r_wind:.3f}</b><br>(p = {p_wind:.3f})",
        showarrow=False,
        align="right",
        bgcolor="rgba(240, 244, 248, 0.9)",
        bordercolor="#CBD5E0",
        borderwidth=1,
        borderpad=6,
        font=dict(size=12, color="#1A202C")
    )


    fig_wind.update_layout(
        title="풍속과 PM10 농도의 관계",
        xaxis_title="풍속 (m/s)",
        yaxis_title="PM10 농도 (㎍/㎥)",
        template="plotly_white",
        legend=dict(orientation="v", yanchor="top", y=1, xanchor="left", x=1.02)
    )
    st.plotly_chart(fig_wind, use_container_width=True)


# =========================================================
# 2. 시기별(1~2월 vs 8~9월) PM10 농도 비교 (선형회귀 대체)
# =========================================================
with col2:
    df_season = df_clean[df_clean['시기'].isin(['1~2월 (겨울)', '8~9월 (여름)'])]
    
    chart_mode = st.radio(
        "온도(시기별) 그래프 유형 선택:",
        ["박스플롯 (분포·중앙값 비교)", "막대그래프 (평균 농도 비교)"],
        horizontal=True,
        label_visibility="collapsed"
    )


    if chart_mode == "박스플롯 (분포·중앙값 비교)":
        fig_temp = px.box(
            df_season, x='시기', y='PM10', color='시기',
            points="all", # 개별 관측 점도 함께 표시
            color_discrete_map={'1~2월 (겨울)': '#3182CE', '8~9월 (여름)': '#E53E3E'},
            title="1~2월 vs 8~9월 PM10 농도 분포 (박스플롯)"
        )
        fig_temp.update_layout(
            xaxis_title="관측 시기",
            yaxis_title="PM10 농도 (㎍/㎥)",
            template="plotly_white",
            showlegend=False
        )
        st.plotly_chart(fig_temp, use_container_width=True)


    else:
        avg_df = df_season.groupby('시기', as_index=False)['PM10'].mean()
        fig_bar = px.bar(
            avg_df, x='시기', y='PM10', color='시기',
            text_auto='.1f', # 막대 위에 평균값 표시
            color_discrete_map={'1~2월 (겨울)': '#3182CE', '8~9월 (여름)': '#E53E3E'},
            title="1~2월 vs 8~9월 평균 PM10 농도 비교"
        )
        fig_bar.update_layout(
            xaxis_title="관측 시기",
            yaxis_title="평균 PM10 농도 (㎍/㎥)",
            template="plotly_white",
            showlegend=False
        )
        st.plotly_chart(fig_bar, use_container_width=True)
