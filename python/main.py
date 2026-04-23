import mysql.connector

conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Singhalsql@2003",
    database="crickbuzz"
)

cursor = conn.cursor()

import streamlit as st
import requests
import pandas as pd

st.set_page_config(page_title="Cricbuzz Dashboard", layout="wide")

API_KEY = "8dea58c3a4mshab6f2439f3b9dd5p121e21jsnf5d21b0ef208"
API_HOST = "cricbuzz-cricket.p.rapidapi.com"

headers = {
    "X-RapidAPI-Key": "8dea58c3a4mshab6f2439f3b9dd5p121e21jsnf5d21b0ef208",
    "X-RapidAPI-Host": "cricbuzz-cricket.p.rapidapi.com"
}

st.title("🏏 Cricbuzz Match Dashboard")

match_option = st.sidebar.selectbox(
    "Select Match Category",
    ["Live", "Upcoming", "Recent"]
)

if match_option == "Live":
    url = " https://cricbuzz-cricket.p.rapidapi.com/matches/v1/live"
elif match_option == "Upcoming":
    url = "https://cricbuzz-cricket.p.rapidapi.com/matches/v1/upcoming"
else:
    url = "https://cricbuzz-cricket.p.rapidapi.com/matches/v1/recent"

format_filter = st.sidebar.selectbox(
    "Filter by Format",
    ["All", "T20", "ODI", "TEST"],
    key="format_filter"
)
def format_score(team_score):
    if not team_score:
        return "Yet to bat"

    innings = team_score.get("inngs1", {})
    runs = innings.get("runs", 0)
    wickets = innings.get("wickets", 0)
    overs = innings.get("overs", 0)

    return f"{runs}/{wickets} ({overs} ov)"


response = requests.get(url, headers=headers)

if response.status_code == 200:
    data = response.json()
    type_matches = data.get("typeMatches", [])

    found_match = False
    match_rows = []


    for match_type in type_matches:
        series_matches = match_type.get("seriesMatches", [])

        for series in series_matches:
            if "seriesAdWrapper" not in series:
                continue

            wrapper = series.get("seriesAdWrapper", {})
            series_name = wrapper.get("seriesName", "Unknown Series")
            matches = wrapper.get("matches", [])

            for match in matches:
                match_info = match.get("matchInfo", {})
                match_score = match.get("matchScore", {})

                team1 = match_info.get("team1", {}).get("teamName", "Team 1")
                team2 = match_info.get("team2", {}).get("teamName", "Team 2")
                match_desc = match_info.get("matchDesc", "N/A")
                match_format = match_info.get("matchFormat", "N/A")
                status = match_info.get("status", "No status available")

                if format_filter != "All" and match_format != format_filter:
                    continue

                team1_score = format_score(match_score.get("team1Score"))
                team2_score = format_score(match_score.get("team2Score"))

                match_rows.append({
                    "Series": series_name,
                    "Match": match_desc,
                    "Format": match_format,
                    "Team 1": team1,
                    "Team 2": team2,
                    "Team 1 Score": team1_score,
                    "Team 2 Score": team2_score,
                    "Status": status,
                    "Category": match_option
                })

                st.subheader(series_name)
                st.write(f"**Match:** {match_desc}")
                st.write(f"**Format:** {match_format}")
                st.write(f"**{team1}:** {team1_score}")
                st.write(f"**{team2}:** {team2_score}")
                st.write(f"**Status:** {status}")
                st.markdown("---")

                found_match = True


            if match_rows:


                df = pd.DataFrame(match_rows)
            else:
                df = pd.DataFrame()


        
    if not df.empty:
        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Matches", len(df))
        col2.metric("Category", match_option)
        col3.metric("Formats", df["Format"].nunique())
        col4.metric("Series", df["Series"].nunique())

        st.subheader("Quick Insights")

        most_common_format = df["Format"].mode()[0]
        top_series = df["Series"].value_counts().idxmax()

        st.write(f"Most matches are in **{most_common_format}** format.")
        st.write(f"Series with the highest match count is **{top_series}**.")
        st.write(f"Total matches displayed: **{len(df)}**.")

        st.subheader("Match Data")
        st.dataframe(df, use_container_width=True)

    if not found_match:
        st.warning(f"No {match_option.lower()} matches found.")

else:
    st.error(f"API request failed with status code: {response.status_code}")


    st.subheader("📊 Charts")

col1, col2 = st.columns(2)

with col1:
    st.write("Matches by Format")
    st.bar_chart(df["Format"].value_counts())

with col2:
    st.write("Matches by Series")
    st.bar_chart(df["Series"].value_counts())

    from collections import Counter

all_teams = list(df["Team 1"]) + list(df["Team 2"])
team_counts = pd.Series(Counter(all_teams)).sort_values(ascending=False).head(10)

st.subheader("🏏 Top Team Appearances")
st.bar_chart(team_counts)


st.subheader("🏟 Match Cards")

for _, row in df.iterrows():
    st.markdown(f"""
    <div style="
        background-color:#f8f9fa;
        padding:18px;
        border-radius:12px;
        margin-bottom:18px;
        border:1px solid #e5e7eb;
        box-shadow:0 2px 8px rgba(0,0,0,0.05);
    ">
        <h4>{row['Team 1']} vs {row['Team 2']}</h4>
        <p><b>{row['Series']}</b></p>
        <p>{row['Match']} | {row['Format']}</p>
        <p>{row['Team 1']}: {row['Team 1 Score']}</p>
        <p>{row['Team 2']}: {row['Team 2 Score']}</p>
        <p>Status: {row['Status']}</p>
    </div>
    """, unsafe_allow_html=True)

cursor = conn.cursor()

for _, row in df.iterrows():
    cursor.execute("""
        INSERT INTO matches
        (series_name, match_desc, match_format, team1, team2, team1_score, team2_score, status, category)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        row["Series"],
        row["Match"],
        row["Format"],
        row["Team 1"],
        row["Team 2"],
        row["Team 1 Score"],
        row["Team 2 Score"],
        row["Status"],
        row["Category"]
    ))

conn.commit()
st.success("Data inserted into MySQL successfully")

           