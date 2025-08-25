from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from transformers import pipeline
import logging

logging.basicConfig(level=logging.INFO)
app = FastAPI()

class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str

text_generator = None

def load_model():
    global text_generator
    try:
        text_generator = pipeline("text-generation", model="microsoft/DialoGPT-small", pad_token_id=50256)
        logging.info("Modelo DialoGPT cargado")
        return True
    except Exception as e:
        logging.error(f"Error cargando DialoGPT: {e}")
        try:
            text_generator = pipeline("text-generation", model="gpt2", pad_token_id=50256)
            logging.info("Modelo GPT-2 cargado como fallback")
            return True
        except Exception as e2:
            logging.error(f"Error cargando GPT-2: {e2}")
            return False

@app.on_event("startup")
async def startup():
    load_model()

@app.get("/")
async def root():
    return {"message": "Backend LangChain", "status": "ready" if text_generator else "error"}

@app.get("/health")
async def health():
    if text_generator:
        return {"status": "ok", "message": "Backend funcionando correctamente"}
    else:
        return {"status": "error", "message": "Modelo no cargado"}

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if not text_generator:
        if not load_model():
            raise HTTPException(status_code=503, detail="Modelo no disponible")
    
    try:
        prompt = f"Human: {request.message}\nBot:"
        result = text_generator(
            prompt, 
            max_length=len(prompt.split()) + 50,  # More tokens for better responses
            do_sample=True, 
            temperature=0.8,  # Higher temperature for more creative responses
            top_p=0.9,  # Added top_p for better quality
            repetition_penalty=1.1  # Prevent repetition
        )
        
        generated = result[0]['generated_text']
        if "Bot:" in generated:
            response = generated.split("Bot:")[-1].split("Human:")[0].strip()
        else:
            response = generated.replace(prompt, "").strip()
        
        if not response or len(response) < 3:
            response = "Lo siento, no pude generar una respuesta adecuada."
        
        return ChatResponse(response=response)
    except Exception as e:
        logging.error(f"Error en chat: {e}")
        raise HTTPException(status_code=500, detail=f"Error interno: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
