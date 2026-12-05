import React, { createContext, useContext, useState } from 'react';

type Draft = { name: string; reason: string; relationship: string; tone: string[]; formality: number; humour: number; memoryDepth: number; phrases: string; avoidTopics: string[]; noInventedFacts: boolean; alwaysLabelAI: boolean; timeLimit: string };
const def: Draft = { name: 'Mum', reason: 'To hear her advice', relationship: 'Parent', tone: ['Warm','Funny'], formality: 30, humour: 70, memoryDepth: 55, phrases: 'beta, khana kha liya?', avoidTopics: ['Illness','money'], noInventedFacts: true, alwaysLabelAI: true, timeLimit: '30 min per day' };
const Ctx = createContext<{draft:Draft; setDraft:(p:Partial<Draft>)=>void; reset:()=>void} | null>(null);
export function PersonaDraftProvider({children}:{children:React.ReactNode}) {
  const [draft,setDraftState]=useState<Draft>(def);
  return <Ctx.Provider value={{draft,setDraft:(p)=>setDraftState(d=>({...d,...p})), reset:()=>setDraftState(def)}}>{children}</Ctx.Provider>;
}
export const usePersonaDraft = ()=>{const v=useContext(Ctx); if(!v) throw new Error('PersonaDraftProvider missing'); return v;};
