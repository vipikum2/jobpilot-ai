const API = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';
export function getToken(){ return localStorage.getItem('jobpilot_token'); }
export async function api(path:string, options:RequestInit={}){
  const headers = new Headers(options.headers || {});
  if(getToken()) headers.set('Authorization', `Bearer ${getToken()}`);
  if(options.body && !(options.body instanceof FormData)) headers.set('Content-Type','application/json');
  const response = await fetch(`${API}${path}`, {...options, headers});
  if(!response.ok) throw new Error((await response.json()).detail || `Request failed: ${response.status}`);
  return response.json();
}
