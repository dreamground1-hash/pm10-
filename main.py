a.metric("전체 행 수", f"{len(df)}행")
b.metric("전체 열 수", f"{len(df.columns)}개")
c.metric("결측치 합계", f"{int(df.isna().sum().sum())}개")
valid_dates = df["날짜"].dropna()
d.metric("포함된 월 수", f"{df.loc[df['날짜'].notna(), '날짜'].dt.to_period('M').nunique()}개월")

if not valid_dates.empty:
    st.write(f"**자료 기간:** {valid_dates.min():%Y-%m-%d} ~ {valid_dates.max():%Y-%m-%d}")
st.write("**자료 구성:** 1~2월 자료 32행과 8~9월 자료 32행을 합쳐 분석합니다.")
st.dataframe(
    pd.DataFrame({"열 이름": df.columns, "자료형": [str(x) for x in df.dtypes],
                  "결측치 수": [int(df[col].isna().sum()) for col in df.columns]}),
    use_container_width=True, hide_index=True
)

with st.expander("원본 데이터 확인"):
    st.dataframe(df, use_container_width=True, hide_index=True)

st.header("2. 데이터 전처리")
analysis_cols = ["PM10", "풍속", "온도", "습도"]
before_n = len(df)
missing_by_row = df[analysis_cols].isna().any(axis=1)
clean = df.dropna(subset=analysis_cols).copy()
after_n = len(clean)

# IQR 기준은 이상치 확인용으로만 사용하며 관측값을 삭제하지 않습니다.
outlier_summary = []
outlier_masks = pd.DataFrame(index=clean.index)
for col in analysis_cols:
    q1 = clean[col].quantile(0.25)
    q3 = clean[col].quantile(0.75)
    iqr = q3 - q1
    low = q1 - 1.5 * iqr
    high = q3 + 1.5 * iqr
    mask = (clean[col] < low) | (clean[col] > high)
    outlier_masks[col] = mask
    outlier_summary.append({
        "변수": col, "IQR 하한": round(low, 3), "IQR 상한": round(high, 3),
        "이상치로 표시된 행 수": int(mask.sum())
    })

x1, x2, x3 = st.columns(3)
x1.metric("전처리 전", f"{before_n}행")
x2.metric("결측치로 제외", f"{int(missing_by_row.sum())}행")
x3.metric("회귀분석 사용", f"{after_n}행")
st.caption("PM10·풍속·온도·습도 중 하나라도 결측값이 있는 행은 분석에서 제외합니다. IQR 이상치는 실제 관측값일 수 있으므로 삭제하지 않고 표시만 합니다.")
st.write("**IQR 기준 이상치 확인**")
st.dataframe(pd.DataFrame(outlier_summary), use_container_width=True, hide_index=True)

if clean.empty:
    st.error("분석에 사용할 수 있는 데이터가 없습니다. 원본 자료의 열 이름과 값을 확인해 주세요.")
    st.stop()

# 회귀선 및 통계값을 계산하는 함수
def regression_stats(data, x_col, y_col="PM10"):
    x = data[x_col].to_numpy(dtype=float)
    y = data[y_col].to_numpy(dtype=float)
    if len(data) < 2 or np.unique(x).size < 2:
        return None
    slope, intercept = np.polyfit(x, y, 1)
    r = float(np.corrcoef(x, y)[0, 1])
    r2 = r ** 2
    return slope, intercept, r, r2

st.header("3. 탐구 질문과 연결된 그래프")
st.caption("종속변수는 PM10이며, PM2.5는 주요 분석에서 사용하지 않습니다.")

# 풍속과 PM10
st.subheader("① 풍속과 PM10 농도의 관계")
wind_result = regression_stats(clean, "풍속")
if wind_result:
    slope, intercept, r, r2 = wind_result
    fig = px.scatter(clean, x="풍속", y="PM10", trendline=None,
                     labels={"풍속": "풍속 (m/s)", "PM10": "PM10 농도 (㎍/㎥)"},
                     title="풍속과 PM10 농도의 관계")
    xs = np.linspace(clean["풍속"].min(), clean["풍속"].max(), 100)
    fig.add_trace(go.Scatter(x=xs, y=slope*xs+intercept, mode="lines",
                             name="선형회귀 추세선"))
    fig.update_layout(template="plotly_white")
    st.plotly_chart(fig, use_container_width=True)
    m1, m2, m3 = st.columns(3)
    m1.metric("회귀계수", f"{slope:.3f}")
    m2.metric("상관계수 r", f"{r:.3f}")
    m3.metric("결정계수 R²", f"{r2:.3f}")
else:
    st.warning("풍속 값이 충분히 다양하지 않아 회귀선을 계산할 수 없습니다.")

# 온도와 PM10
st.subheader("② 온도와 PM10 농도의 관계")
temp_result = regression_stats(clean, "온도")
if temp_result:
    slope, intercept, r, r2 = temp_result
    fig = px.scatter(clean, x="온도", y="PM10",
                     labels={"온도": "온도 (℃)", "PM10": "PM10 농도 (㎍/㎥)"},
                     title="온도와 PM10 농도의 관계")
    xs = np.linspace(clean["온도"].min(), clean["온도"].max(), 100)
    fig.add_trace(go.Scatter(x=xs, y=slope*xs+intercept, mode="lines",
                             name="선형회귀 추세선"))
    fig.update_layout(template="plotly_white")
    st.plotly_chart(fig, use_container_width=True)
    m1, m2, m3 = st.columns(3)
    m1.metric("회귀계수", f"{slope:.3f}")
    m2.metric("상관계수 r", f"{r:.3f}")
    m3.metric("결정계수 R²", f"{r2:.3f}")
else:
    st.warning("온도 값이 충분히 다양하지 않아 회귀선을 계산할 수 없습니다.")

# 계절별 PM10 분포 비교
st.subheader("③ 겨울(1~2월)과 여름(8~9월)의 PM10 농도 비교")
season_data = clean[clean["시기"].isin(["1~2월 (겨울)", "8~9월 (여름)"])].copy()
if not season_data.empty:
    fig_box = px.box(season_data, x="시기", y="PM10", color="시기", points="all",
                     labels={"시기": "관측 시기", "PM10": "PM10 농도 (㎍/㎥)"},
                     title="겨울과 여름의 PM10 농도 분포 비교")
    fig_box.update_layout(template="plotly_white", showlegend=False)
    st.plotly_chart(fig_box, use_container_width=True)

    avg = season_data.groupby("시기", as_index=False)["PM10"].mean()
    fig_bar = px.bar(avg, x="시기", y="PM10", color="시기", text_auto=".1f",
                     labels={"시기": "관측 시기", "PM10": "평균 PM10 농도 (㎍/㎥)"},
                     title="겨울과 여름의 평균 PM10 농도 비교")
    fig_bar.update_layout(template="plotly_white", showlegend=False)
    st.plotly_chart(fig_bar, use_container_width=True)
    st.dataframe(avg.rename(columns={"시기": "관측 시기", "PM10": "평균 PM10 농도 (㎍/㎥)"}),
                 use_container_width=True, hide_index=True)
else:
    st.warning("계절별 비교에 사용할 자료가 없습니다.")

