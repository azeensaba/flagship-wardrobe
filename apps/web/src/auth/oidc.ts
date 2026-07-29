import {UserManager} from "oidc-client-ts";
const mode=import.meta.env.VITE_AUTH_MODE ?? "development";
export const isOidc=mode==="oidc";
export const manager=isOidc?new UserManager({authority:import.meta.env.VITE_OIDC_AUTHORITY,client_id:import.meta.env.VITE_OIDC_CLIENT_ID,redirect_uri:window.location.origin,response_type:"code",scope:"openid profile email",automaticSilentRenew:true}):null;
export async function getAccessToken(){return (await manager?.getUser())?.access_token ?? null}
