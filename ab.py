import joblib as jb
try:
    f=jb.load('final_model.pkl')
    print("sucess")
except Exception as e:
    print(e)