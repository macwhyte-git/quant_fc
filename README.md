# quant_fc
Football match prediction and analytics engine


## 1 The development roadmap
This is the order I'd suggest we follow.
1. Build the historical results dataset
   
   Retrieve Championship and Premier League fixtures and results. Store the original API responses.
2. Clean and validate the data
   
   Handle missing scores, postponed matches, duplicate fixtures, team IDs and dates.
3. Explore the historical data
   
   Calculate league averages, team scoring rates, home advantage and goal distributions.
4. Build the first Poisson model
   
   Estimate attacking and defensive strengths and calculate score probabilities.
5. Backtest the model
   
   Test predictions against historical matches using chronological evaluation, log loss and Brier score.
6. Improve the model
   
   Introduce Dixon–Coles, time weighting, Elo ratings and eventually additional match statistics.


   ##  2. Our plan of attack
I would separate this into five stages.
1. Explore the API response
   
   Make a small request for Championship fixtures and inspect the JSON structure.
   
   We want to understand exactly what API-Football returns, including nested fields, missing values and pagination.
2. Design our storage system
   
   Decide how raw API responses and cleaned match results will be stored.
   
   We should establish this before collecting the entire season.
3. Build the ingestion process
   
   Write a small Python script that retrieves the season's completed fixtures and saves the raw responses.
4. Build the transformation process
   
   Convert the raw JSON into a clean, consistent match-results dataset.
5. Validate the dataset
   
   Check match counts, missing scores, duplicate fixtures, dates and team identities.

   