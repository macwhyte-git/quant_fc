## Remove a folder

# example 

git rm -r --cached src/quant_fc.egg-info
git commit -m "Stop tracking egg-info folder"
git push

## Remove a file

# example 

git rm --cached path/to/file
git commit -m "Stop tracking ignored file"
git push