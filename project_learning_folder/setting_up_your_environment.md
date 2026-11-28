#### Setting up your python virtual environment

## Setting up the venv

# This command sets it up
.venv\Scripts\Activate.ps1

# if there's a security error
run this first:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# To reactivate it again in the future
.venv\Scripts\Activate.ps1

That's right, it's the same command. 

# To deactivate the environment
deactivate