import { useRoute } from '../../lib/router';
import { InvitePage } from './Invite';
import { Landing } from './Landing';
import { LinkPage } from './Link';
import { Forgot, SignIn } from './SignIn';
import { SignUp } from './SignUp';

/** Everything a person sees before signing in. A deep link leads to the sign-in page. */
export default function AuthScreens() {
  const { path: [a, b] } = useRoute();
  if (a === 'invite' && b) return <InvitePage token={b} />;
  if (a === 'link') return <LinkPage />;
  if (a === 'signup') return <SignUp />;
  if (a === 'forgot') return <Forgot />;
  return a ? <SignIn /> : <Landing />;
}
