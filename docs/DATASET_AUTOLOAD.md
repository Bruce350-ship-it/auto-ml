# 📊 Dataset Auto-Load Feature

## Feature Added
When you select or upload a dataset in the Home module, it is now **automatically loaded** into your Notebook session as the variable `df`.

### How It Works
1. **Select Dataset**: You pick a file in the Home module.
2. **Notebook Connects**: When you open the Notebook, it connects to the WebSocket.
3. **Auto-Load**: The frontend automatically sends a `load_dataset` command.
4. **Backend Action**: The backend reads your CSV file and assigns it to the variable `df` in the persistent session.
5. **Ready to Use**: You can immediately use `df` in your code cells.

---

## Test It Now

### Step 1: Select a Dataset
1. Go to the **Home** module.
2. Upload a CSV file OR select an existing one from the list.
3. Ensure it shows as "Selected".

### Step 2: Open Notebook
1. Navigate to the **Notebook** module.
2. Wait a moment for the connection (check console for "Dataset loaded" message).

### Step 3: Run Code
Add a code cell and run:

```python
# df is already loaded!
print("Dataset Shape:", df.shape)
print("\nColumns:", df.columns.tolist())
print("\nFirst 5 rows:")
print(df.head())
```

### Expected Output
You should see the shape, columns, and data of your selected CSV file without needing to run `pd.read_csv(...)` manually!

---

## Troubleshooting
If `df` is not defined:
1. Check browser console for `✅ Dataset loaded` message.
2. If you see `❌ Dataset load error`, check the file path.
3. Try refreshing the page if the dataset was just uploaded.
