# Demand Forecasting Notebook — Demo Talk Track

## Opening (before running anything)

"What I'm going to show you is an end-to-end ML pipeline for demand forecasting — built entirely inside Snowflake. No external tools, no data movement, no infrastructure to manage. Everything from raw data to production predictions happens right here in a Snowflake Notebook."

---

## 1. Data Loading (SQL cells: raw_orders + parts_catalog)

"Let's start with the data. I have two tables sitting in Snowflake — an orders table and a parts catalog."

*Run the raw_orders cell.*

"This is about 6,300 order records spanning from January 2023 through early 2025. You can see we have order dates, part IDs, categories like Brakes and Filters, regional breakdowns, quantities, and pricing. Notice this SQL cell ran in 132 milliseconds — the data is already here, there's no ETL step, no CSV export, no waiting for a data pipeline. The data lives where the compute happens."

*Run the parts_catalog cell.*

"And here's our parts catalog — 30 SKUs across categories like Brakes, Filters, Engine, Suspension. You can see lead times, suppliers, pricing. This is the reference data that an auto parts distributor would maintain."

**Key message:** "In a traditional ML workflow, a data scientist would need to extract this data, move it to their laptop or a separate ML server. Here, we just query it directly. Zero data movement."

---

## 2. Data Exploration & Cleansing (data_exploration + data_cleansing cells)

*Run the data_exploration cell.*

"Now we switch to Python — and this is the beauty of Snowflake Notebooks. SQL and Python live side by side. We're loading the data via Snowpark's `session.sql()` and immediately exploring it with pandas."

"A few things to call out: 92.3% of orders are Completed, about 4.4% Cancelled, 3.2% Returned — that's a realistic distribution. And importantly — zero nulls across every column. Clean data."

*Run the data_cleansing cell.*

"We filter down to completed orders only and remove quantity outliers at the 1st and 99th percentiles. That takes us from 6,287 records down to 5,764 — we removed 523 records. This is standard data hygiene before feeding into a model."

**Key message:** "All of this exploration is running on Snowflake's elastic compute. If this were a billion-row table, the same code would work — the warehouse auto-scales. No Spark cluster to provision, no memory errors on a laptop."

---

## 3. Demand Visualization (demand_visualization cell)

*Run the demand_visualization cell.*

"Before we model anything, let's look at the demand patterns visually. These are the top four categories by volume — Filters, Brakes, Engine, and Suspension."

"A few things jump out. Filters — our highest-volume category — you can see clear seasonality with peaks and troughs. Brakes shows a similar pattern with some sharp spikes, probably seasonal. Engine parts have that big spike around mid-2024. Suspension is lower volume but steady."

"This is exactly the kind of signal we want our model to capture — weekly seasonality, category-level trends, regional variation."

---

## 4. Feature Engineering (feature_engineering cell)

*Run the feature_engineering cell.*

"This is where the domain knowledge comes in. We're aggregating to weekly demand by category and region, then engineering 23 features."

"The highlights:"
- "**Cyclical encoding** — sin and cos transforms of week-of-year and month. This tells the model that week 52 and week 1 are close together, not 51 weeks apart."
- "**Lag features** — what was demand 1, 2, and 4 weeks ago? This captures momentum."
- "**Rolling averages** — 4-week and 8-week moving averages smooth out noise and capture trend."
- "**Order-level features** — average unit price, order count, unique parts per week."

"We end up with a 3,146-row feature matrix. All of this runs inside Snowflake — no sensitive business data leaving the secure perimeter."

**Key message:** "Feature engineering is often the most data-intensive part of ML. Snowflake's columnar engine makes these rolling windows and lag calculations extremely fast. And every transformation is logged in query history for full reproducibility."

---

## 5. Model Training (model_training cell)

*Run the model_training cell.*

"Now we train an XGBoost regressor. A couple of important design choices here."

"First — the **temporal split**. We sort by week and take the first 80% for training, last 20% for testing. This is critical. A random split would leak future data into the training set. We're evaluating the model the way it would actually be used — predicting future demand from past patterns."

"The results:"
- "**MAE of 0.81 units** — on average, we're off by less than one unit per week per category-region combination."
- "**RMSE of 1.61** — penalizes larger errors more heavily, still very tight."
- "**R-squared of 0.9227** — the model explains 92% of the variance in weekly demand."

"That's a strong model, especially given the granularity — we're forecasting at the category-region-week level."

---

## 6. Model Evaluation (model_evaluation cell)

*Run the model_evaluation cell.*

"Three diagnostic plots here."

"**Left — Actual vs Predicted scatter.** Points hugging the red diagonal line means good predictions. You can see it's tight across the range, with a few outliers at high-demand weeks — which is expected."

"**Center — Feature importance.** ORDER_COUNT and DEMAND_ROLLING_4W dominate — that makes intuitive sense. Recent order activity and short-term trend are the strongest signals. WEEK_OF_YEAR and DEMAND_LAG_2 capture seasonality and momentum. Notice AVG_UNIT_PRICE is in the top ten — price sensitivity affecting demand."

"**Right — Residual distribution.** Centered tightly around zero, slight right tail. This tells us the model isn't systematically over- or under-predicting."

---

## 7. Model Registry (register_model cell)

*Run the register_model cell.*

"Now we register the model in Snowflake's Model Registry. This is one line of code — `reg.log_model()` — and it stores the model object, the version, the performance metrics, and a description."

"Why does this matter? Three reasons:"
1. "**Governance** — every model version is tracked with the same RBAC as your data. You know who trained it, when, and what data went in."
2. "**No infrastructure** — no separate MLflow server, no SageMaker endpoint to maintain. It's native to Snowflake."
3. "**SQL-callable** — once registered, analysts can call this model directly from SQL. No Python required for inference."

"You can see it logged successfully — DEMAND_FORECAST_XGBOOST v1, with our MAE, RMSE, and R2 metrics attached."

---

## 8. Inference & Write Back (inference + forecast_summary cells)

*Run the inference cell.*

"Finally, we score the test set and write 630 forecast rows back to a Snowflake table — `DEMAND_FORECASTS`."

"Look at the sample output. For each week, category, and region, we have actual demand, predicted demand, the residual, and the absolute percentage error. You can see most predictions are right on — residuals of 0 or 1, single-digit percentage errors."

*Run the forecast_summary cell.*

"And here's the accuracy breakdown by category. Electrical and Climate are nearly perfect — 0% median error. Brakes and Filters, our highest-volume categories, show 12-14% median error, which is expected given their higher variance. Engine is at 14.3%. Overall, very strong."

"The bar chart confirms it — the blue (actual) and coral (predicted) bars are nearly identical across all eight categories."

**Key message:** "These predictions are now sitting in a governed Snowflake table, immediately queryable by our Streamlit dashboard, BI tools, or any downstream pipeline. No file exports, no S3 buckets, no glue code."

---

## Closing

"So what you've just seen is a complete ML workflow — data loading, exploration, feature engineering, model training, evaluation, registry, and inference — all running natively in Snowflake. The data never left the platform. The model is versioned and governed. And the predictions are instantly available to the business."

"Next, let me show you the parts failure prediction notebook, which uses the same pattern but with XGBoost classification."

---
---

# Parts Failure Prediction Notebook — Demo Talk Track

## Transition

"So we just saw demand forecasting — predicting *how much* of each part to stock. Now let's flip to the other side of the problem: predicting *which vehicles are about to fail*. If you can anticipate failures before they happen, you can proactively schedule service, pre-position parts, and reduce costly emergency repairs."

"Same approach — everything runs natively in Snowflake."

---

## 1. Data Loading (SQL cell: vehicle_data)

*Run the vehicle_data cell.*

"Here we have 5,000 vehicle service history records — ran in 136 milliseconds. Each row is a vehicle with its make, model year, current mileage, region, driving conditions, annual miles driven, and service history."

"Look at the variety — Toyota Camry, Honda Civic, Ford F-150, Chevrolet Silverado — spanning model years 2010 through recent. Mileage ranges from 14,000 to over 190,000. Driving conditions tagged as Normal, Moderate, or Severe. This is exactly the kind of fleet data an auto parts distributor or service network would have."

**Key message:** "Vehicle service data often contains PII and sensitive repair records. Running the ML pipeline directly in Snowflake means the data never leaves the secure perimeter. Row-access policies, column masking, and audit logging apply automatically — no additional security engineering required."

---

## 2. Exploratory Data Analysis (eda cell)

*Run the eda cell.*

"5,000 vehicles total. The failure rate — meaning vehicles that experienced a failure within 90 days — is displayed right at the top."

"Vehicle model distribution is perfectly balanced — 625 vehicles per model across all eight makes. That's intentional for a clean demo, but the model handles imbalanced data too."

"Driving conditions split: Normal 1,737, Moderate 1,731, Severe 1,532. And again — zero nulls. Clean dataset."

---

## 3. Visualization (visualization cell)

*Run the visualization cell.*

"Six diagnostic plots here — let me walk through the key insights."

"**Top row — distributions by failure status.** The mileage histogram shows failed vehicles skew slightly higher-mileage — makes intuitive sense. Brake wear percentage — you can see the orange 'failure' bars really separate from blue 'no failure' above 0.6 or so. Battery voltage — failed vehicles cluster at the lower end. These are the signals the model will learn."

"**Bottom row — failure rates by dimension.** By vehicle model — Toyota Camry and Chevrolet Silverado have the highest failure rates, around 50-55%. Ford Explorer is lowest. By driving conditions — Severe conditions drive about 55% failure rate versus around 30% for Normal. That's a 25-point spread. And by model year — there's a cyclical pattern, with spikes around 2012 and 2022-2024."

"This tells us we have strong, learnable signal in the data."

---

## 4. Feature Engineering (feature_eng cell)

*Run the feature_eng cell.*

"We engineer 19 features from the raw data. The highlights:"

- "**VEHICLE_AGE** — calculated as 2026 minus model year."
- "**MILES_PER_YEAR** — current mileage divided by vehicle age. Captures usage intensity."
- "**SERVICE_OVERDUE** — binary flag if months since last service exceeds 6."
- "**HIGH_MILEAGE** — binary flag for vehicles over 100,000 miles."
- "**BRAKE_CRITICAL** — brake wear above 80%."
- "**BATTERY_LOW** — battery voltage below 0.3."
- "**MILES_SINCE_SERVICE_RATIO** — miles since last service relative to annual miles. Captures how overdue a vehicle really is."
- "**REPAIR_FREQUENCY** — number of prior repairs per year of vehicle age."

"Categorical variables — driving conditions, region, vehicle model — are encoded numerically."

"Final matrix: 5,000 vehicles by 19 features. Compact, information-dense, and ready for modeling."

---

## 5. Model Training (model_training cell)

*Run the model_training cell.*

"XGBoost classifier this time. A few things to note about the setup."

"We use an 80/20 stratified split — `stratify=y` ensures both train and test sets have the same failure rate proportion. Train: 4,000 vehicles, test: 1,000."

"The classifier uses `scale_pos_weight` to handle any class imbalance — it automatically adjusts the weight of positive vs negative examples."

"Results:"
- "**AUC-ROC of 0.9624** — that's outstanding. An AUC above 0.95 means the model almost perfectly separates vehicles that will fail from those that won't."
- "**Overall accuracy: 93%**"
- "**No Failure class** — precision 0.89, recall 0.98. When the model says a vehicle is safe, it's right 98% of the time."
- "**Failure class** — precision 0.98, recall 0.89. When the model predicts failure, it's right 98% of the time. It catches 89% of actual failures."
- "**F1-scores: 0.93 for both classes** — balanced performance."

"For a parts distributor, that precision-recall tradeoff is excellent. You'd rather have a few false alarms than miss a real failure."

---

## 6. Model Evaluation (model_eval cell)

*Run the model_eval cell.*

"Three diagnostic plots."

"**Left — ROC Curve.** AUC = 0.962 — the curve hugs the top-left corner, well above the random baseline diagonal. This model has excellent discriminative power."

"**Center — Confusion Matrix.** Out of 1,000 test vehicles: 452 correctly predicted no failure, 480 correctly predicted failure. Only 10 false positives — vehicles we said would fail that didn't — and 58 false negatives — failures we missed. That 10-to-58 ratio is exactly right for a proactive maintenance scenario: we're flagging aggressively with very few wasted service calls."

"**Right — Feature Importance.** BRAKE_CRITICAL is the dominant feature by far — makes total sense, critical brake wear is the strongest failure signal. Then SERVICE_OVERDUE, HIGH_MILEAGE, BATTERY_LOW. Notice these are our engineered binary flags — they're more predictive than the raw continuous variables. That's good feature engineering in action. NUM_PRIOR_REPAIRS, MONTHS_SINCE_LAST_SERVICE, BRAKE_WEAR_PCT, CURRENT_MILEAGE, MILES_SINCE_LAST_SERVICE, and BATTERY_VOLTAGE round out the top 10."

---

## 7. Model Registry (register_model cell)

*Run the register_model cell.*

"Same pattern as before — one call to `reg.log_model()` and the classifier is registered in Snowflake's Model Registry as PARTS_FAILURE_CLASSIFIER v1, with the AUC-ROC metric of 0.9624 attached."

"Both models — the demand forecaster and the failure classifier — now live side by side in the same governed registry. Same RBAC, same versioning, same audit trail."

---

## 8. Inference & Risk Scoring (inference cell)

*Run the inference cell.*

"Now we score all 5,000 vehicles and write the results to `VEHICLE_RISK_SCORES`."

"Each vehicle gets a failure probability from 0 to 100 and a risk tier — Low, Medium, or High — based on probability thresholds."

"The distribution: 2,554 High risk, 2,331 Low risk, 115 Medium. That binary split with a thin Medium band is typical of a well-calibrated classifier — most vehicles are clearly safe or clearly at risk."

"Look at the top 10 highest-risk vehicles — all scoring 100% failure probability, all High tier. Honda CR-V, Nissan Altima, Toyota RAV4 — Brakes and Electrical are the likely failure categories. These are the vehicles you'd want to proactively reach out to for service."

**Key message:** "These risk scores are now in a governed Snowflake table, ready for the Streamlit dashboard, for integration into a CRM, or for automated service notifications. The entire pipeline — from raw service history to actionable risk scores — ran in under a minute, entirely within Snowflake."

---

## Closing & Transition to Streamlit

"So across these two notebooks, you've seen Snowflake handle both ML patterns — regression for demand forecasting and classification for failure prediction. Same platform, same governance, same workflow."

"Now let me show you how the business actually consumes these predictions. Let's switch to the Streamlit dashboard — it reads directly from the output tables we just created, no data movement, real-time."

---
---

# Streamlit Dashboard — Demo Talk Track

## Opening

"So we've built two ML pipelines — demand forecasting and parts failure prediction. The data scientists are happy. But the real question is: how does the business use these predictions day-to-day?"

"This is a Streamlit app running natively in Snowflake. No separate web server, no deployment pipeline, no infrastructure. It reads directly from the prediction tables we just created. And it's governed by the same RBAC as everything else — only users with the right role can see this data."

---

## 1. Demand Forecasting Tab

*Click the "Demand Forecasting" tab (should be selected by default).*

"This first tab is the demand forecasting dashboard. At the top, you have two filters — Category and Region — so a supply chain manager can drill into exactly what they care about."

*Select Category: Brakes, Region: Midwest.*

"Let's look at Brakes in the Midwest. Four KPIs across the top:"
- "**Avg weekly demand: 9 units** — that's the actual historical average."
- "**Avg predicted: 8 units** — our model's forecast."
- "**Median error: 15.1%** — for this specific category-region slice."
- "**Forecast rows: 16** — 16 weeks of forecast data."

"The line chart below shows actual vs predicted demand week-by-week from late August through mid-December. The blue actual line and the red predicted line track closely — you can see the model captures the spikes around late October and mid-December, and the dips in September and November."

"Below that, the bar chart shows forecast accuracy by category — average actual demand in blue versus average predicted in coral. You can quickly see where the model is tightest and where there's room for improvement."

**Key message:** "A supply chain planner can open this dashboard every Monday morning, filter to their region, and immediately see what to order this week. No waiting for a report, no emailing the analytics team. Self-service, real-time, governed."

---

## 2. Parts Failure Risk Tab

*Click the "Parts Failure Risk" tab.*

"Now the failure prediction side. This is where a service operations manager or fleet manager would live."

### Risk Tier Distribution

"First chart — risk tier distribution. You can see the clear separation: about 2,300 vehicles in Low risk, a thin band of roughly 115 in Medium, and over 2,500 in High risk. The model is decisive — most vehicles are clearly safe or clearly at risk, with very few ambiguous cases in the middle."

### Failure Probability by Category

"Next — failure probability broken down by likely failure category. Brakes leads at about 85% average failure probability, then Electrical around 68%, Engine at 60%, Suspension at 42%, and General at 22%. This tells the parts team exactly which categories to pre-stock for proactive service campaigns."

### High-Risk Vehicles Table

"This is the actionable table — high-risk vehicles requiring attention. Each row is a specific vehicle with its VIN, model, year, mileage, region, and brake wear indicator."

"Look at the mix — a 2013 Toyota Camry with 140K miles in the Northeast, a 2014 Honda Civic at 190K in the Southeast, a 2010 Ford F-150 at 153K. These are real-world profiles: aging vehicles, high mileage, critical brake wear. A service advisor could call these customers today and say, 'Based on your vehicle's profile, we recommend scheduling a brake inspection.' That's proactive — not reactive."

### Mileage vs Failure Probability Scatter

"Finally, the scatter plot at the bottom — mileage on the x-axis, failure probability on the y-axis. You can see the High-risk cluster sitting at 100% probability across a range of mileages. This confirms the model isn't just using mileage as a proxy — it's combining mileage with brake wear, battery voltage, service history, and driving conditions to make a nuanced prediction."

**Key message:** "This entire dashboard is Streamlit in Snowflake — the app code, the data, and the compute are all in one platform. There's no API layer, no ETL to refresh, no stale data. When the notebooks re-run with new data, the dashboard updates instantly."

---

## Final Closing

"So to wrap up — you've seen the full picture today:"

1. "**Demand Forecasting** — XGBoost regression predicting weekly parts demand with 92% R-squared, registered in Snowflake's Model Registry."
2. "**Parts Failure Prediction** — XGBoost classification identifying at-risk vehicles with 96% AUC-ROC, also registered and governed."
3. "**Streamlit Dashboard** — a self-service analytics layer that reads directly from the ML output tables, filterable, interactive, and running natively in Snowflake."

"Everything — the data, the notebooks, the models, the app — lives in one platform. One governance model, one set of roles, one audit trail. No data movement, no infrastructure to manage, no glue code holding it together."

"That's the Snowflake ML story for auto parts: from raw data to business insight, entirely within the platform you already trust with your data."
