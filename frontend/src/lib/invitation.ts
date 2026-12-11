import { toast } from '../ui/kit';
import { day } from './format';

/** Text to send by hand. It holds no secret: only someone who has confirmed the invited address can accept. */
export const copyInvitation = async (to: string, i: { email: string; role_label: string; expires_at: string }) => {
  const text = `You are invited to ${to} on SafeSite 360 as ${i.role_label.toLowerCase()}.\n\n`
    + `Open ${window.location.origin}/#/signup and create your account with exactly this address: ${i.email}\nChoose "Join one later" when asked for your organisation.\n`
    + `Already have an account? Sign in and accept the invitation there.\n\nValid until ${day(i.expires_at)}.`;
  try { await navigator.clipboard.writeText(text); toast(`Invitation for ${i.email} copied. Paste it into WhatsApp or an email.`); } catch { toast('The invitation could not be copied. Allow clipboard access and try again.', 'error'); }
};
