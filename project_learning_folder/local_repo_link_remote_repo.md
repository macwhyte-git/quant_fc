# Step 1:

git branch -M main

Why?

# Step 2:

git remote add origin https://github.com/macwhyte-git/quant_fc.git  

Why?

# Step 3:

CHeck connection has been established with:

git remote -v

# Step 4:

git push -u origin main

# Step 5:

git push 

now uploads changes

git pull 

now downloads changes

## If GitHub repo already has files, casing merge issues then:

# pull and merge

git pull origin main --allow-unrelated-histories

resolve merge and then

git push -u origin main