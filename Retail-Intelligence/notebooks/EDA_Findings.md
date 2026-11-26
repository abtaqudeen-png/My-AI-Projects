# Exploratory Data Analysis (EDA)
## Retail Intelligence Project

### 1. Dataset Overview
- Dataset: Store Sales - Favorita
- Records: 3,000,888
- Columns: 6
- Stores: 54
- Product Families: 33
- Date Range: 2013-01-01 to 2017-08-15

### 2. Data Quality
- Missing values: 0
- Duplicate rows: 0
- Date converted to datetime.

### 3. Sales Distribution
- Mean sales: 357.78
- Median sales: 11
- Maximum sales: 124,717
- Sales distribution is strongly right-skewed.
- Many records have zero sales.

### 4. Time Analysis
- Overall sales show an upward trend.
- Daily sales fluctuate considerably.
- Sunday has the highest average daily sales.
- Thursday has the lowest average daily sales.

### 5. Product Families
Top categories by total sales:
- GROCERY I: 31.99%
- BEVERAGES: 20.21%
- PRODUCE: 11.43%
- CLEANING: 9.08%
- DAIRY: 6.01%

The top three categories account for 63.63% of total sales.

### 6. Promotions
Average sales generally increase with the number of products on promotion.
This is an observed association, not proof of causation.

### 7. Modeling Implications
- Include day-of-week features.
- Include product family as a feature.
- Evaluate model performance separately by product family.
- Account for zero and highly skewed sales.
- Consider promotion-related features.
- Use time-based validation rather than random splitting.

### 8. Limitations
- Promotion analysis is descriptive and does not establish causality.
- Inventory and lead-time data are not available in the original dataset.
