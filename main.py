import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from scipy import stats


# ---------------------------------------------------------
# [가정] df에는 '날짜'(datetime), '풍속', '온도', 'PM10' 컬럼이 있다고 가정합니다.
# 실제 코드의 변수명과 컬럼명에 맞게 수정해 주세요.
# ---------------------------------------------------------


# 결측치 제거 (기존 안내 문구 기준)
df_clean = df.dropna(subset=['PM10', '풍속', '온도']).copy()


# 월(Month) 추출하여 1~2월 / 8~9월 시즌 구분 컬럼 생성
df_clean['월'] = pd.to_datetime(df_clean['날짜']).dt.month
df_clean['시기'] = df_clean['월'].apply(
    lambda m: '1~2월 (겨울)' if m in [1, 2] else ('8~9월 (여름)' if m in [8, 9] else '기타')
)


st.subheader("2. 탐구 질문과 연결된 그래프")
st.caption(f"회귀 그래프에 사용된 관측 행: {len(df_clean)} / {len(df)}행")


col1, col2 = st.columns(2)


# =========================================================
# 1. 풍속과 PM10 농도의 관계 (상관계수 r 및 p-value 표시)
# =========================================================
with col1:
    # 피어슨 상관계수 및 p-value 계산
    r_wind, p_wind = stats.pearsonr(df_clean['풍속'], df_clean['PM10'])
    
    # 회귀선 계산
    slope, intercept, _, _, _ = stats.linregress(df_clean['풍속'], df_clean['PM10'])
    x_range = np.linspace(df_clean['풍속'].min(), df_clean['풍속'].max(), 100)
    y_pred = slope * x_range + intercept


    fig_wind = go.Figure()
    
    # 산점도
    fig_wind.add_trace(go.Scatter(
        x=df_clean['풍속'], y=df_clean['PM10'],
        mode='markers', name='실제 관측값',
        marker=dict(color='#3182CE', size=8, opacity=0.8)
    ))
    
    # 선형회귀 추세선
    fig_wind.add_trace(go.Scatter(
        x=x_range, y=y_pred,
        mode='lines', name='선형회귀 추세선',
        line=dict(color='#90CDF4', width=2)
    ))


    # 그래프 우측 상단에 상관계수 박스 추가
    fig_wind.add_annotation(
        xref="paper", yref="paper",
        x=0.95, y=0.95,
        text=f"<b>상관계수 (r) = {r_wind:.3f}</b><br>(p-value = {p_wind:.3f})",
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
# 2. 온도와 PM10 농도의 관계 (1~2월 vs 8~9월 그룹별 분석)
# =========================================================
with col2:
    # 분석할 두 시기만 필터링
    df_season = df_clean[df_clean['시기'].isin(['1~2월 (겨울)', '8~9월 (여름)'])]
    
    # 표현 방식 선택 탭 (계절별 회귀선 vs 계절별 분포 비교)
    view_mode = st.radio(
        "온도 그래프 표현 방식 선택:",
        ["계절별 분리 추세선 (산점도)", "계절별 농도 분포 비교 (박스플롯)"],
        horizontal=True,
        label_visibility="collapsed"
    )


    if view_mode == "계절별 분리 추세선 (산점도)":
        fig_temp = go.Figure()
        colors = {'1~2월 (겨울)': '#3182CE', '8~9월 (여름)': '#E53E3E'}
        line_colors = {'1~2월 (겨울)': '#90CDF4', '8~9월 (여름)': '#FEB2B2'}
        
        annotations_text = []


        for season in ['1~2월 (겨울)', '8~9월 (여름)']:
            sub = df_season[df_season['시기'] == season]
            if len(sub) > 1:
                r_s, _ = stats.pearsonr(sub['온도'], sub['PM10'])
                sl, ic, _, _, _ = stats.linregress(sub['온도'], sub['PM10'])
                xr = np.linspace(sub['온도'].min(), sub['온도'].max(), 50)
                
                # 산점도
                fig_temp.add_trace(go.Scatter(
                    x=sub['온도'], y=sub['PM10'],
                    mode='markers', name=f'{season} 관측값',
                    marker=dict(color=colors[season], size=8, opacity=0.85)
                ))
                # 그룹별 추세선
                fig_temp.add_trace(go.Scatter(
                    x=xr, y=sl * xr + ic,
                    mode='lines', name=f'{season} 추세선 (r={r_s:.2f})',
                    line=dict(color=line_colors[season], width=2.5)
                ))


        fig_temp.update_layout(
            title="시기별(1~2월 vs 8~9월) 온도와 PM10 농도의 관계",
            xaxis_title="온도 (℃)",
            yaxis_title="PM10 농도 (㎍/㎥)",
            template="plotly_white"
        )
        st.plotly_chart(fig_temp, use_container_width=True)


    else:
        # 선형회귀 대신 계절 간 분포
