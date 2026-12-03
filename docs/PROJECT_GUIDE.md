# WheelRate — the project in plain English

This guide explains what WheelRate does, how its parts work together, and what to say when you present it. The code is the source of truth; this guide describes the current files in this project.

## 1. The idea in one minute

WheelRate is a website that estimates a used car's price in Pakistan. A person enters details such as the car's make, model, year, mileage, fuel, and city. The browser sends those details to a Python service. The service prepares the details in the same format used when the model learned from past listings, asks the saved model for an estimate, then sends the result back to the browser.

The estimate comes from a machine-learning method called **multiple linear regression**. In everyday terms, it learns how several car details tend to relate to listed prices, then combines those patterns to estimate a price. It is an estimate based on this dataset, not a guaranteed sale price or a live market quote.

## 2. The whole journey

```text
Past car listings (CSV)
       ↓
Train the model once (ml/train.py)
       ↓ saves a model and car-list options
Website (frontend/) ←→ Python API (api/)
       ↓                  ↓
Person enters car → model estimates price
       └──── browser displays the result ←──┘
```

There are three main parts:

1. **Model preparation (`ml/`)** — learns from the CSV and saves what it learned.
2. **Backend (`api/`)** — receives requests, checks them, prepares the car details, runs the model, and returns the answer.
3. **Frontend (`frontend/`)** — the web page a person uses to enter details and see the answer.

The model is trained before the website starts. The API loads the saved model once at startup, then reuses it for each estimate. This avoids repeating the training work for every person who clicks Predict.

## 3. What is in each folder?

| File or folder | Plain-English job |
| --- | --- |
| `data/pakistan_used_cars_clean.csv` | The table of past car listings used for learning and for populating the form. |
| `ml/features.py` | The shared recipe for turning car details into the numbers and categories the model expects. Training and live predictions both use it. |
| `ml/train.py` | Reads the listings, sets aside some rows to check the model, trains two models, measures them, and saves model files and form options. |
| `ml/artifacts/car_price_model.joblib` | The saved trained models and supporting information. It is created by running training; it is not currently present in this checkout. |
| `ml/artifacts/ui_options.json` | The saved lists and ranges used to populate the website's form. |
| `api/schemas.py` | The rules for what a prediction request and response should look like. |
| `api/main.py` | The web service: loads saved files, provides endpoints, validates car selections, and runs predictions. |
| `frontend/index.html` | The page's content and form elements. |
| `frontend/styles.css` | The page's colors, layout, and responsive styling. |
| `frontend/app.js` | Connects the form to the API, handles dropdowns and results, and saves favorites in the browser. |
| `tests/verify_app.py` | A script that checks API behavior and frontend files. |
| `requirements.txt` | The Python packages needed by the project. |
| `Dockerfile` | Instructions for building a packaged version to run on a container hosting service. It installs packages and trains the model while building. |
| `README.md` | Short instructions for running and deploying the project. |

## 4. How the model learns

### First, it turns car details into model inputs

A model needs numbers, so `ml/features.py` applies the same preparation steps to training listings and to a person's submitted car:

- **Age** is calculated as `2020 − Year`. The data uses 2020 as its reference year, so this is the dataset's age measure, not necessarily the car's age today.
- **Mileage in thousands** is kilometres divided by 1,000. For example, 60,000 km becomes 60.
- **Missing-mileage marker** records whether mileage was absent. If it is absent, the model fills in a typical mileage: first for that condition and year, then for that condition, and finally with the overall training-data median.
- **Text categories** such as brand, model, fuel, condition, transaction type, and city are turned into columns of zeros and ones. This is called **one-hot encoding**. For example, a row might have a 1 in the Honda column and 0 in other brand columns.

The saved list of feature columns makes sure a live car is represented using exactly the same columns and order as the training data. Otherwise the model could read the wrong values in the wrong places.

### Then it trains and checks two versions

`ml/train.py` divides the listings into two groups: about 80% for learning and 20% for checking. It learns the missing-mileage medians from the learning group, too, so information from the check group does not sneak into training. This is called **avoiding data leakage**.

It compares:

- **Simple model:** uses only the car's age.
- **Multiple model:** uses age, mileage, missing-mileage status, and the encoded categories.

The comparison is made on the held-back test rows. The code reports:

- **MAE:** the average size of the model's errors, in lakh. Smaller is better. It is not a promise that every estimate will be within this amount.
- **RMSE:** another average error measure that gives larger mistakes extra weight. Smaller is better.
- **R²:** how much of the price variation the model accounts for on this test set. Closer to 1 is generally better; it does not mean “percent accurate.”
- **Non-positive predictions:** how many test predictions were zero or below zero, which would not be useful displayed prices.

The model equation is a weighted sum: a starting value plus a learned contribution for each input. A coefficient tells how the estimate changes when one input changes while the other inputs stay the same. Category columns also have their own learned contributions. This is why the age and mileage coefficients alone do not explain a whole prediction.

The guide previously listed specific metric and coefficient values. Those values should be treated as results from a particular training run, not permanent facts: `train.py` prints the current results. The saved model file is absent from this checkout, so run training before starting the API.

## 5. What happens when someone uses the site?

### When the page opens

1. FastAPI serves the HTML page and its CSS and JavaScript files.
2. The browser asks `GET /options` for brands, models, cities, fuels, conditions, and slider limits.
3. The form is filled from those saved options. The model list depends on the selected brand, and the earliest year is adjusted for the selected model.

### When Predict is clicked

1. JavaScript gathers the chosen details and sends them as JSON to `POST /predict`.
2. Pydantic, through `api/schemas.py`, checks required fields and basic limits such as year and mileage. Invalid input is rejected with an HTTP 422 response.
3. `api/main.py` also checks that the model belongs to the chosen brand and that the other categories appear in the dataset's options.
4. The request is converted into a one-row table. `ml/features.py` transforms it in the same way as training data.
5. The saved multiple regression model calculates a raw estimate.
6. The API returns the estimate, a comparison estimate from the age-only model, some model details, and matching listing statistics when available.
7. The browser displays the result card.

The API sets a minimum displayed estimate of **0.5 lakh**. It also displays a range made by adding and subtracting the test-set MAE from the estimate (with the low end floored at 0.5 lakh). Explain this as a simple error-based guide, **not** a formal confidence interval or a guarantee that the real price falls inside it. The response includes the raw regression output too, so a negative raw estimate remains visible for transparency.

## 6. The API endpoints

An **API** is a set of defined ways for programs to exchange information. Here the browser and Python service exchange JSON over HTTP.

| Endpoint | What it does |
| --- | --- |
| `GET /` | Shows the website. |
| `GET /options` | Returns form choices and limits derived from the CSV. |
| `GET /health` | Reports that the service is running and returns training/test counts and model comparison metrics. |
| `POST /predict` | Accepts a car's details and returns price estimates and related information. |
| `GET /docs` | FastAPI's interactive API reference (Swagger UI). |

`uvicorn` is the program that runs the FastAPI service and listens for web requests. **FastAPI** maps URLs to Python functions. **Pydantic** checks the shape and basic validity of incoming data. **pandas** handles tables and columns. **NumPy** supplies numerical helpers. **scikit-learn** trains and runs regression. **joblib** saves and reloads the trained Python objects. The browser uses plain HTML, CSS, and JavaScript; there is no React or Node app here.

## 7. What the browser adds

The frontend gives users custom searchable dropdowns, year and mileage sliders, and a checkbox for unknown mileage. After prediction it shows the estimated value in PKR and lakh, the simple range, and matching listing statistics. It can save up to 20 estimates in the browser's `localStorage` (the browser's local storage); these saved estimates are on that device/browser, not in a project database. The Model Insights panel fetches the comparison from `/health`.

## 8. Running the project

From the project folder, first create the saved model files, then start the web service:

```bash
python -m ml.train
uvicorn api.main:app --reload
```

Open `http://127.0.0.1:8000` for the website or `http://127.0.0.1:8000/docs` for the API documentation. The first command needs the CSV and packages from `requirements.txt`. Training creates `ml/artifacts/car_price_model.joblib` and updates `ml/artifacts/ui_options.json`. The API checks for both files and will stop with an explanatory error if either is missing.

The Dockerfile packages the app for a container host. It copies the CSV and code, installs packages, trains the model inside the container, then starts Uvicorn on the host-provided port (7860 by default).

## 9. Show the code as you explain the project

Use this in order during your presentation. The line numbers below match the current code. In your editor, open the file and use “Go to Line” (often Ctrl+G). A **row** is one car listing; a **column** is one kind of detail, such as year or price. You do not need to read code aloud: point to it, then say the plain-English explanation.

### Your beginner-friendly code tour

#### 1. Show where the data comes from

Open `ml/train.py` and go to lines **40–52**. At line 42, `pd.read_csv(...)` means “open the spreadsheet file and read it into the program.” Lines 43–45 check that all listings use the same reference year. Lines 47–52 count the listings and missing mileage, then return the table.

**Say:** “The project starts by reading past car listings from a spreadsheet. Each row is one car listing, and the columns describe that car and its listed price.”

#### 2. Show how it saves some cars for a fair check

Open `ml/train.py` and go to lines **151–168**. Line 153 reads the data. Line 156 divides it into two groups: 80% to teach the model and 20% to check its guesses. Line 157 works out typical mileage for listings that have no mileage. Lines 159–163 prepare the two groups. Lines 166–168 train and check the models.

**Say:** “Most listings teach the model. We hide 20% from it, then use those listings like an exam to see how well it learned.”

#### 3. Show how the project changes car details into something the model can use

Open `ml/features.py` and go to lines **42–52**. Line 48 copies the car table. Line 49 calculates age as reference year minus the car's year. Here the reference year is 2020, so it is the dataset's age measure, not the car's age today. Line 50 marks mileage as missing or present. Line 51 fills in missing mileage and changes kilometres to thousands (60,000 km becomes 60). Line 52 returns the prepared details.

Then go to `ml/features.py` lines **55–67**. Lines 62–64 turn words such as Honda and Karachi into number columns. Lines 65–66 make sure each new car has the same columns in the same order as the training data.

**Say:** “The model needs numbers, so this code prepares the car details. It also makes sure the training cars and the website car are described in exactly the same format.”

#### 4. Show the two models being taught

Open `ml/train.py` and go to lines **82–100**. Line 89 teaches a simple model using only age. Line 92 checks its guesses against the hidden listings. Line 94 teaches the larger model using all the car details. Line 95 checks that one too. Lines 96–100 collect the results so they can be compared.

**Say:** “We compare an age-only model with a model that considers age, mileage, make, model, fuel, condition, sale type, and city.”

If you want to explain the scores, show `ml/train.py` lines **72–79**. MAE is the average size of the model's mistake, in lakh. R² is a score describing how well the predictions follow price differences in the test listings. You do not need to explain the formulas. Use the scores printed by the latest training run.

#### 5. Show how the website service loads the trained model

Open `api/main.py` and go to lines **36–47**. Lines 39–42 check whether the saved files exist. Lines 43–44 load the trained model and form choices when the service starts. Line 46 marks where startup is complete; the model stays ready for requests.

**Say:** “We train the model before starting the website. When the website service starts, this code loads the trained model once so it is ready to answer price requests.”

Then show `api/main.py` lines **120–140**. `/health` reports status and model scores. `/options` gives the website its dropdown choices. Show lines **143–147** too: `/predict` is where the browser sends a car to get an estimate. These URL names are called API endpoints.

#### 6. Follow one car through a prediction

Open `api/schemas.py` lines **10–18**. These lines list the details the service expects and set basic limits for year and mileage.

Then open `api/main.py` lines **73–99**. This checks that the selected model belongs to the selected make, and checks that fuel, condition, sale type, and city are recognized choices.

Then show `api/main.py` lines **143–178**. Lines 151–156 prepare the car using the same recipe used during training. Line 161 asks the model to estimate its price. Line 162 sets the minimum displayed estimate to half a lakh. Lines 165–167 make the rough range from the model's average test error. Lines 173–178 package the answer to send back to the browser.

**Say:** “The service checks the car details, converts them into the same format as the training examples, asks the model for an estimate, and sends the result back. The range is a rough guide based on past errors, not a guarantee.”

#### 7. Show the webpage sending the car and displaying the answer

Open `frontend/app.js` lines **445–499**. Lines 467–476 collect the form choices into one package. Lines 482–486 send that package to `/predict`. Lines 487–493 receive the answer and show it on the page. Lines 494–495 show an error if the request fails.

Then show `frontend/app.js` lines **417–443**. This puts the estimate, range, and notes into the result card.

**Say:** “This is the browser part. It sends the car details to the backend, gets the estimate back, and displays it.” Then demonstrate a prediction in the actual website.

#### 8. End with what the project can and cannot promise

**Say:** “WheelRate estimates prices from the listings in its dataset. Its answer depends on those examples, so it is not guaranteed to match today's market price. The full journey is: past listings teach the model, the website sends a car to the API, and the API returns an estimate.”

You do not need to explain every symbol or line of Python. If someone asks a technical question, you can point to the relevant code and explain its job using the sentences above.

## 10. A presentation you can say out loud

> “WheelRate estimates used-car prices from past Pakistan car listings. It has three parts: a machine-learning training script, a FastAPI backend, and a browser-based website. The training script compares a simple age-only model with a model that uses age, mileage, make, model, fuel, condition, transaction type, and city. When a user submits a car, the backend checks the details, prepares them using the same rules as training, and asks the saved model for an estimate. The website shows the estimate and a rough range based on the model's average test error. It is a data-based estimate, not a guaranteed market price.”

If asked “Why do you need feature preparation?”, say: “The model can only use numbers in a consistent layout. Feature preparation turns details like brand and city into numeric inputs and handles missing mileage. We share the same preparation code between training and prediction so both sides speak the same format.”

If asked “How do you know whether the model is useful?”, say: “We hold back 20% of the listings and check predictions against their listed prices. We report average error and R², and compare the full model with a simpler age-only baseline. The result describes performance on this dataset split; it does not guarantee future market performance.”

If asked “What are the limitations?”, say: “The model learns from the listings in this CSV, which may be incomplete, noisy, or no longer representative of current prices. Its estimate depends on the fields available in the data and it does not account for every detail of a car's condition or the live market.”

## 11. Quick glossary

- **Training:** letting the algorithm learn patterns from examples with known prices.
- **Prediction/inference:** using the trained model to estimate a price for a new set of details.
- **Feature:** an input the model uses, such as age, mileage, or city.
- **Artifact:** a saved output from training, such as the model file or options JSON.
- **Endpoint/route:** a URL where the API performs a particular job.
- **JSON:** a text format for sending named values between the browser and backend.
- **Baseline:** a simpler model used as a point of comparison.
- **Lakh:** 100,000 rupees; 1 lakh PKR is PKR 100,000.
