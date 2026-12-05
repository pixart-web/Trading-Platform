"use client";
import {FormEvent,useState} from "react";
import {PocketAlphaLogo} from "@/components/pocketalpha-logo";
export default function LoginPage(){
 const [user,setUser]=useState("operator"),[pin,setPin]=useState(""),[error,setError]=useState(""),[busy,setBusy]=useState(false);
 async function submit(event:FormEvent){
  event.preventDefault();setBusy(true);setError("");
  try {
   const response=await fetch("/api/auth/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({user,pin})});
   if(!response.ok){const value=await response.json().catch(()=>({}));throw Error(value.detail??"Invalid credentials");}
   const next=new URLSearchParams(location.search).get("next")??"/overview";
   const target=new URL(next,location.origin);
   // A fresh document avoids pre-authentication redirect entries in the router prefetch cache.
   location.assign(next.startsWith("/")&&!next.startsWith("//")&&target.origin===location.origin?target.href:"/overview");
  } catch(failure){setError(failure instanceof Error?failure.message:"Unable to sign in");setBusy(false);}
 }
 return <main className="auth-page"><form className="auth-card" onSubmit={submit}><PocketAlphaLogo/><h1>PocketAlpha</h1><p>Operator access</p><label>User<input value={user} onChange={e=>setUser(e.target.value)} autoComplete="username"/></label><label>PIN<input value={pin} onChange={e=>setPin(e.target.value.replace(/\D/g,"").slice(0,6))} inputMode="numeric" maxLength={6} autoComplete="current-password"/></label>{error&&<div role="alert" className="auth-error">{error}</div>}<button disabled={busy||pin.length!==6}>{busy?"Signing in…":"Sign in"}</button><button type="button" className="auth-link" onClick={()=>setError("PIN recovery will be enabled when SMTP is configured.")}>Forgot PIN?</button></form></main>;
}
