from fastapi import FastAPI
app=FastAPI(title="Flagship Wardrobe API",version="0.1.0")
@app.get("/")
async def root()->dict[str,str]: return {"service":"wardrobe-api"}
