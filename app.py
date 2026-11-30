import streamlit as st
import pandas as pd
import openai
import matplotlib.pyplot as plt 
import seaborn as sns

st.set_page_config(page_title="Hotel Data Merger", page_icon="🏨", layout="wide")

client = openai.OpenAI(api_key=st.secrets["OPENAI_API_KEY"])

# Session state initialization
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'df' not in st.session_state:
    st.session_state.df = None
if 'data_summary' not in st.session_state:
    st.session_state.data_summary = None

#   3: Đưa hàm cache lên cấp cao nhất (top-level)
@st.cache_data
def convert_df(dataframe):
    return dataframe.to_csv(index=False).encode('utf-8')

# Write title & description
st.title("Upload and Preview Data")
st.write("Upload two hotel data files, merge on `Hotel ID`, and preview")

# Sidebar for file upload
with st.sidebar:
    st.header("Data Upload")
    rev_exp_file = st.file_uploader("Upload Revenue and Expenses (xlsx)", type=['xlsx'])
    loc_file = st.file_uploader("Upload Location (xlsx)", type=['xlsx'])

    if rev_exp_file and loc_file:
        #   2: Bọc toàn bộ bước đọc và merge file trong try...except
        try:
            with st.spinner("Reading and merging files..."):
                df_rev_exp = pd.read_excel(rev_exp_file)
                df_loc = pd.read_excel(loc_file)

                # Merge file on 'Hotel ID'
                df = df_rev_exp.merge(df_loc, on='Hotel ID', how="left")
                st.session_state.df = df

                # Lưu summary vào session_state
                st.session_state.data_summary = {
                    "shape": df.shape,
                    "columns": df.columns.tolist(),
                    "dtypes": df.dtypes.to_list(),
                    "sample": df.head(3).to_dict(),
                    "stats": df.describe().to_dict() if not df.empty else {}
                }

            st.success(f"Merged successfully: {df.shape[0]} rows x {df.shape[1]} columns.")

            # Data Summary trong sidebar
            with st.expander("Data Summary", expanded=True):
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Total rows", df.shape[0])
                    st.metric("Total columns", df.shape[1])
                with col2:
                    st.metric("Memory Usage", f"{df.memory_usage().sum() / 1024:.1f} KB")
                    st.metric("Missing values", df.isnull().sum().sum())

            # Nút tải file CSV
            csv = convert_df(df)
            st.download_button(
                "Download Full Merged Data as CSV",
                data=csv,
                file_name='merged_hotel_data.csv',
                mime='text/csv'
            )

        except KeyError:
            st.error("Column 'Hotel ID' not found in one of the uploaded files.")
        except Exception as e:
            st.error(f"Error reading or merging files: {e}")
            st.info("Please make sure both files are valid Excel (.xlsx) formats.")
    else:
        st.session_state.df = None
        st.info("Please upload two Excel files to proceed.")

if st.session_state.df is not None:
    for msg in st.session_state.messages:
        with st.chat_message(msg['role']):
            st.markdown(msg['content'])

    user_input = st.chat_input("Ask a question about your data")

    if user_input:
        st.session_state.messages.append({'role': 'user', 'content': user_input})

        with st.chat_message('user'):
            st.markdown(user_input)

        df = st.session_state.df
        if len(df) > 100:
            data_context = f"""
            Data shape: {st.session_state.data_summary['shape']},
            Columns: {', '.join(st.session_state.data_summary['columns'])},
            Data types: {st.session_state.data_summary['dtypes']},
            Sample row: {st.session_state.data_summary['sample']},
            Basic statistics: {st.session_state.data_summary['stats']}
            """
        else:
            data_context = f"""
            Full dataset:
            {df.to_string()}
            """

        system_prompt = f"""
        You are a helpful data analyst assistant specialized in Hospitality.
        The user has uploaded a CSV file with the following information:
        {data_context}

        The data is loaded in a pandas Dataframe called 'df'.

        Guidelines:
        - Answer the user's question clearly and concisely.
        - If the question requires analysis, write Python code using pandas, matplotlib, or seaborn.
        - Use st.write() to display calculated tables or text outputs from Python code.
        - For visualization, always use plt.figure(figsize=(10, 6)) before plotting and include plt.tight_layout().
        - Always validate data before operations (check for nulls, data types, etc.).
        - Always add titles and labels to plots.

        When writing code:
        - Import statements are already done (pandas as pd, matplotlib.pyplot as plt, seaborn as sns, streamlit as st).
        - The dataframe is available as 'df'.
        """

        with st.chat_message("assistant"):
            with st.spinner("Analyzing your data..."):
                try:
                    #   4: Dùng model OpenAI hợp lệ
                    response = client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=[
                            {"role": "system", "content": system_prompt},
                            *st.session_state.messages
                        ],
                        max_completion_tokens=1500
                    )

                    reply = response.choices[0].message.content
                    st.markdown(reply)

                    #   3: Đưa khối try...except vào bên trong vòng lặp for
                    if "```python" in reply:
                        code_blocks = reply.split("```python")
                        for i in range(1, len(code_blocks)):
                            code = code_blocks[i].split("```")[0]
                            try:
                                plt.figure(figsize=(10, 6))
                                exec_globals = {
                                    'df': df,
                                    'pd': pd,
                                    'plt': plt,
                                    'sns': sns,
                                    'st': st
                                }
                                exec(code.strip(), exec_globals)

                                fig = plt.gcf()
                                if fig.get_axes():
                                    st.pyplot(fig)
                                plt.close()
                            except Exception as e:
                                st.error(f"Code execution error: {e}")

                    st.session_state.messages.append({"role": "assistant", "content": reply})
                except Exception as e:
                    st.error(f"Error generating response: {str(e)}")
                    st.info("Please try again or rephrase your question.")

else:
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.info("Please upload a CSV file to start")
        st.markdown("### Example questions you can ask")
        st.markdown("""
- What are the main trends in my data?
- Show me a correlation matrix
- Create a bar chart of the top 10 categories
- What's the average value by month?
- Are there any outliers in the price column?
        """)