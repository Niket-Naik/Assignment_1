import streamlit as st
import requests
import pymysql
import pandas as pd
import time

API_KEY = "dc23630b-762f-4ba5-aaa9-82894edbce70"
BASE_URL = "https://api.harvardartmuseums.org"

def get_db_connection():
    return pymysql.connect(
        host="localhost",
        user="root",
        password="nsnk",
        database="harvard",
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )

if 'all_records' not in st.session_state:
    st.session_state.all_records = []
if 'selected_classification' not in st.session_state:
    st.session_state.selected_classification = ""
if 'data_collected' not in st.session_state:
    st.session_state.data_collected = False

st.title("🏛️ Harvard Art Museums Data Collector")

st.header("📊 Data Collection")

@st.cache_data
def get_classifications():
    url = f"{BASE_URL}/classification"
    params = {"apikey": API_KEY, "size": 100}
    response = requests.get(url, params=params)
    if response.status_code == 200:
        data = response.json()
        classifications = [
            item['name']
            for item in data.get('records', [])
            if item.get('objectcount', 0) >= 2500
        ]
        return sorted(classifications)
    return []

classifications = get_classifications()
selected_classification = st.selectbox(
    "Select Classification:",
    options=classifications,
    index=0 if classifications else None
)
st.session_state.selected_classification = selected_classification

col1, col2, col3 = st.columns(3)

with col1:
    if st.button("📥 Collect Data"):
        if selected_classification:
            with st.spinner(f"Collecting {selected_classification} data..."):
                all_records = []
                url = f"{BASE_URL}/object"
                for page_num in range(1, 26):
                    params = {
                        "apikey": API_KEY,
                        "size": 100,
                        "page": page_num,
                        "classification": selected_classification
                    }
                    try:
                        response = requests.get(url, params=params)
                        if response.status_code == 200:
                            data = response.json()
                            all_records.extend(data.get("records", []))
                            st.progress(page_num / 25)
                        else:
                            st.error(f"Error fetching page {page_num}: {response.status_code}")
                            break
                    except Exception as e:
                        st.error(f"Error: {e}")
                        break
                st.session_state.all_records = all_records
                st.session_state.data_collected = True
                st.success(f"✅ Collected {len(all_records)} records for {selected_classification}")
                st.balloons()  # 🎉 Floating balloons animation
        else:
            st.warning("Please select a classification first.")

with col2:
    if st.button("👀 Show Data"):
        if st.session_state.data_collected and st.session_state.all_records:
            # --------------- Improved triple column view ---------------
            metadata, media, colors = [], [], []
            for i in st.session_state.all_records:
                metadata.append({
                    "id": i['id'],
                    "title": i['title'],
                    "culture": i.get('culture'),
                    "period": i.get('period'),
                    "century": i.get('century'),
                    "medium": i.get('medium'),
                    "dimensions": i.get('dimensions'),
                    "description": i.get('description'),
                    "department": i.get('department'),
                    "classification": i.get('classification'),
                    "accessionyear": i.get('accessionyear'),
                    "accessionmethod": i.get('accessionmethod')
                })
                media.append({
                    "objid": i['objectid'],
                    "imagecount": i.get('imagecount'),
                    "mediacount": i.get('mediacount'),
                    "colorcount": i.get('colorcount'),
                    "rank": i.get('rank'),
                    "datebegin": i.get('datebegin'),
                    "dateend": i.get('dateend')
                })
                color_details = i.get('colors')
                if color_details:
                    for j in color_details:
                        colors.append({
                            "objid": i['objectid'],
                            "color": j['color'],
                            "spectrum": j['spectrum'],
                            "hue": j['hue'],
                            "percent": j['percent'],
                            "css3": j['css3']
                        })

            colA, colB, colC = st.columns(3)
            with colA:
                st.subheader("Metadata")
                st.dataframe(pd.DataFrame(metadata).head(100))  # sample
            with colB:
                st.subheader("Media")
                st.dataframe(pd.DataFrame(media).head(100))
            with colC:
                st.subheader("Colours")
                st.dataframe(pd.DataFrame(colors).head(100))
            st.info(f"Total records collected: {len(st.session_state.all_records)}")
        else:
            st.warning("No data collected yet. Please click 'Collect Data' first.")

with col3:
    if st.button("💾 Insert into SQL"):
        if st.session_state.data_collected and st.session_state.all_records:
            with st.spinner("Inserting data into database..."):
                try:
                    mydb = get_db_connection()
                    cursor = mydb.cursor()
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS metadata(
                            id int, title text, culture text, period text, century text, medium text,
                            dimensions text, description text, department text, classification text,
                            accessionyear int, accessionmethod text)
                    """)
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS media(
                            objid int, imagecount int, mediacount int, colorcount int,
                            `rank` int, datebegin int, dateend int)
                    """)
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS colors(
                            objid int, color text, spectrum text, hue text, percent real, css3 text)
                    """)
                    metadata, media, colors = [], [], []
                    for record in st.session_state.all_records:
                        metadata.append((
                            record.get('id'),
                            record.get('title', ''),
                            record.get('culture', ''),
                            record.get('period', ''),
                            record.get('century', ''),
                            record.get('medium', ''),
                            record.get('dimensions', ''),
                            record.get('description', ''),
                            record.get('department', ''),
                            record.get('classification', ''),
                            record.get('accessionyear'),
                            record.get('accessionmethod', '')
                        ))
                        media.append((
                            record.get('objectid'),
                            record.get('imagecount', 0),
                            record.get('mediacount', 0),
                            record.get('colorcount', 0),
                            record.get('rank', 0),
                            record.get('datebegin', 0),
                            record.get('dateend', 0)
                        ))
                        color_details = record.get('colors', [])
                        for color in color_details:
                            colors.append((
                                record.get('objectid'),
                                color.get('color', ''),
                                color.get('spectrum', ''),
                                color.get('hue', ''),
                                color.get('percent', 0.0),
                                color.get('css3', '')
                            ))
                    cursor.executemany("""INSERT INTO metadata VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""", metadata)
                    cursor.executemany("""INSERT INTO media VALUES (%s,%s,%s,%s,%s,%s,%s)""", media)
                    if colors:
                        cursor.executemany("""INSERT INTO colors VALUES (%s,%s,%s,%s,%s,%s)""", colors)
                    mydb.commit()
                    st.success(f"✅ Successfully inserted {len(metadata)} records into the database!")
                    st.snow()  # ❄️ celebratory snow animation
                except Exception as e:
                    st.error(f"❌ Database error: {e}")
                finally:
                    cursor.close()
                    mydb.close()
        else:
            st.warning("No data to insert. Please collect data first.")

st.markdown("---")

# Query & Visualization Section (unchanged)
st.header("🔍 Query & Visualization")
queries = {
    "Select a query": "SELECT 1",
    # 🏺 artifact_metadata Queries
    "1.Artifacts from the 11th century (Byzantine culture)": """
        SELECT * FROM metadata WHERE century = '11th century' AND culture = 'Byzantine'
    """,
    "2.Unique cultures in artifacts": """
        SELECT DISTINCT culture FROM metadata WHERE culture IS NOT NULL
    """,
    "3.Artifacts from the Archaic Period": """
        SELECT * FROM metadata WHERE period = 'Archaic Period'
    """,
    "4.Artifact titles ordered by accession year desc": """
        SELECT title FROM metadata ORDER BY accessionyear DESC
    """,
    "5.Artifact count per department": """
        SELECT department, COUNT(*) as count FROM metadata GROUP BY department
    """,
    "6.Artifacts created after the year 1800": """
        SELECT * FROM metadata WHERE accessionyear > 1800
    """,
    "7.Artifacts missing description text": """
        SELECT id, title FROM metadata WHERE description IS NULL OR description = ''
    """,
    "8.Artifact count per century (accession year > 1000)": """
        SELECT century, COUNT(*)
        FROM metadata
        WHERE accessionyear > 1000
        GROUP BY century
        ORDER BY COUNT(*) DESC
    """,
    "9.Top 3 departments with most artifacts": """
        SELECT department, COUNT(*) AS artifact_count
        FROM metadata
        GROUP BY department
        ORDER BY artifact_count DESC
        LIMIT 3
    """,

    # 🖼️ artifact_media Queries
    "10.Artifacts with more than 1 image": """
        SELECT * FROM media WHERE imagecount > 1
    """,
    "11.Average rank of all artifacts": """
        SELECT AVG(`rank`) as average_rank FROM media
    """,
    "12.Artifacts with colorcount > mediacount": """
        SELECT * FROM media WHERE colorcount > mediacount
    """,
    "13.Artifacts created between 1500 and 1600": """
        SELECT * FROM metadata WHERE accessionyear BETWEEN 1500 AND 1600
    """,
    "14.Artifacts with no media files": """
        SELECT COUNT(*) as no_media_files FROM media WHERE mediacount = 0
    """,
    "15.Artifacts and media info (mediacount > 0)": """
        SELECT m.title, me.imagecount, me.mediacount
        FROM metadata m
        JOIN media me ON m.id = me.objid
        WHERE me.mediacount > 0
    """,

    # 🎨 artifact_colors Queries
    "16.Distinct hues in dataset": """
        SELECT DISTINCT hue FROM colors WHERE hue IS NOT NULL
    """,
    "17.Top 5 most used colors by frequency": """
        SELECT color, COUNT(*) AS frequency 
        FROM colors 
        GROUP BY color 
        ORDER BY frequency DESC 
        LIMIT 5
    """,
    "18.Average coverage percentage for each hue": """
        SELECT hue, AVG(percent) as average_coverage FROM colors GROUP BY hue
    """,
    "19.All colors for a given artifact ID": """
        SELECT color FROM colors WHERE objid = %s
    """,
    "20.Total number of color entries": """
        SELECT COUNT(*) as total_colors FROM colors
    """,
    "21.Maximum color coverage for each artifact": """
        SELECT objid, MAX(percent) AS max_color_coverage
        FROM colors
        GROUP BY objid
    """,
    "22.Artifacts with color hues containing 'Red'": """
        SELECT DISTINCT m.title 
        FROM metadata m 
        JOIN colors c ON m.id = c.objid 
        WHERE c.hue LIKE '%Red%'
    """,
    "23.Artifacts with no colors associated": """
        SELECT m.title
        FROM metadata m
        LEFT JOIN colors c ON m.id = c.objid
        WHERE c.objid IS NULL
    """,

    # 🔗 Join-Based Queries
    "24.Titles and hues for Byzantine artifacts": """
        SELECT m.title, c.hue
        FROM metadata m
        JOIN colors c ON m.id = c.objid
        WHERE m.culture = 'Byzantine'
    """,
    "25.All artifact titles with associated hues": """
        SELECT m.title, c.hue
        FROM metadata m
        LEFT JOIN colors c ON m.id = c.objid
    """,
    "26.Artifacts - title, culture, and media rank (period not null)": """
        SELECT m.title, m.culture, me.`rank`
        FROM metadata m
        JOIN media me ON m.id = me.objid
        WHERE m.period IS NOT NULL
    """,
    "27.Artifacts ranked in top 10 that include hue 'Grey'": """
        SELECT m.title
        FROM metadata m
        JOIN media me ON m.id = me.objid
        JOIN colors c ON m.id = c.objid
        WHERE c.hue = 'Grey' AND me.`rank` <= 10
    """,
    "28.Artifact classification count and average media count": """
        SELECT m.classification, COUNT(*) AS artifact_count, AVG(me.mediacount) AS average_media_count
        FROM metadata m
        JOIN media me ON m.id = me.objid
        GROUP BY m.classification
    """

}

selected_query = st.selectbox("Select a query:", options=list(queries.keys()))
params = []
if selected_query == "Artifacts by century and culture":
    col1, col2 = st.columns(2)
    with col1:
        century = st.text_input("Century:", "11th century")
    with col2:
        culture = st.text_input("Culture:", "Byzantine")
    params = [century, culture]
elif selected_query == "Artifacts from specific century range":
    col1, col2 = st.columns(2)
    with col1:
        start_year = st.number_input("Start year:", value=1500, min_value=0)
    with col2:
        end_year = st.number_input("End year:", value=1600, min_value=0)
    params = [start_year, end_year]

if st.button("🚀 Run Query"):
    if selected_query != "Select a query":
        with st.spinner("Executing query..."):
            try:
                mydb = get_db_connection()
                cursor = mydb.cursor()
                query = queries[selected_query]
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                results = cursor.fetchall()
                if results:
                    df = pd.DataFrame(results)
                    st.subheader("Query Results")
                    st.dataframe(df, use_container_width=True)
                    st.info(f"Total results: {len(df)}")
                else:
                    st.info("No results found for this query.")
            except Exception as e:
                st.error(f"❌ Query execution error: {e}")
            finally:
                cursor.close()
                mydb.close()
    else:
        st.warning("Please select a query to execute.")

st.markdown("---")
st.markdown("**Harvard Art Museums API Data Collector** | Built with Streamlit")
