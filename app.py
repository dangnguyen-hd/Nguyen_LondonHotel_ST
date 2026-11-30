import streamlit as st
import pandas as pd

# Write title
st.title("Upload and Preview Data")

# Write description
st.write("Upload two hotel data files, merge on `Hotel ID`, and preview")

# Add file upload widget for revenue and expenses file
rev_exp_file = st.file_uploader("Upload Revenue and Expenses (xlsx)", type='xlsx')

# Add file upload widget for location file
loc_file = st.file_uploader("Upload Location (xlsx)", type='xlsx')

# Check if both files have been uploaded
if rev_exp_file and loc_file:
    # Display a spinner while files are being processed
    with st.spinner("Reading and merging files..."):
        # Read in revenue and expenses file
        df_rev_exp = pd.read_excel(rev_exp_file)
        # Read in location file
        df_loc = pd.read_excel(loc_file)

        #Merge file on 'Hotel ID'
        df = (
            df_rev_exp.merge(df_loc, on='Hotel ID', how="left")
        )

        # Display success message when files are merged
        st.success("File merged successfully")

        # Add subheader for merged data preview
        st.subheader("Merged Data Preview")

        # Display first 10 rows or merge data
        st.dataframe(df.head(10))

        # Cache computations that return data
        @st.cache_data # Gọi cache đã lưu của Streamlit session

        # Create DataFrame to CSV Conversion function
        def convert_df(df):
            return df.to_csv(index = False).encode('utf-8') # Encode mặc định

        # Convert merged dataframe to CSV for download
        csv = convert_df(df)

        # Add download button to allow users to download merged data as CSV file
        st.download_button(
            "Download Full Merged Data as CSV",
            data = csv,
            file_name='merged_hotel_data.csv',
            mime='text/csv'
        )
else:
    st.info("Please upload two files to proceed")