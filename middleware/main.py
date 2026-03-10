from fastapi import FastAPI, Depends
from fastapi.responses import StreamingResponse
from fastapi import HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
import asyncio

from database import db_manager, get_db
from llm_client import llm_manager
from models import ChatSession, ChatMessage
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

# Crea le tabelle nel DB all'avvio
db_manager.Base.metadata.create_all(bind=db_manager.engine)

app = FastAPI(title="LLM API")

class StreamRequest(BaseModel):
    session_id: str
    username: str
    message: str
    title: str = "Nuova Chat"

@app.get("/sessions/{username}")
def get_user_sessions(username: str, db: Session = Depends(get_db)):
    sessions = db.query(ChatSession).filter(ChatSession.username == username).order_by(ChatSession.created_at.desc()).all()
    return [{"id": s.id, "title": s.title} for s in sessions]

@app.get("/messages/{session_id}")
def get_session_messages(session_id: str, db: Session = Depends(get_db)):
    messages = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at).all()
    return [{"role": m.role, "content": m.content} for m in messages]

@app.post("/chat/stream")
async def chat_stream(req: StreamRequest, db: Session = Depends(get_db)):
    session = db.query(ChatSession).filter(ChatSession.id == req.session_id).first()
    if not session:
        session = ChatSession(id=req.session_id, username=req.username, title=req.title)
        db.add(session)
        db.commit()      
        db.refresh(session) 
    
    user_msg = ChatMessage(session_id=req.session_id, role="user", content=req.message)
    db.add(user_msg)
    db.commit()

    history = db.query(ChatMessage).filter(ChatMessage.session_id == req.session_id).order_by(ChatMessage.created_at).all()
    langchain_msgs = [SystemMessage(content="Sei un assistente AI utile e preciso.")]
    for msg in history:
        if msg.role == "user":
            langchain_msgs.append(HumanMessage(content=msg.content))
        else:
            langchain_msgs.append(AIMessage(content=msg.content))

    async def event_generator():
        full_response = ""
        try:
            async for chunk in llm_manager.llm.astream(langchain_msgs):
                if chunk.content:
                    testo = chunk.content
                    full_response += testo
                    yield testo  # Invia il testo nudo e crudo!
        finally:
            if full_response:
                with db_manager.SessionLocal() as bg_db:
                    ai_msg = ChatMessage(session_id=req.session_id, role="assistant", content=full_response)
                    bg_db.add(ai_msg)
                    bg_db.commit()

    return StreamingResponse(event_generator(), media_type="text/plain")


@app.delete("/sessions/{session_id}")
def delete_session(session_id: str, db: Session = Depends(get_db)):
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Sessione non trovata")
    
    db.query(ChatMessage).filter(ChatMessage.session_id == session_id).delete()
    
    db.delete(session)
    db.commit()
    
    return {"status": "success", "message": "Chat eliminata correttamente"}