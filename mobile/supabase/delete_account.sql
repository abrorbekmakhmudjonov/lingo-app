-- Lets a signed-in learner delete their own account (Google Play requires this).
-- Run once in Supabase > SQL Editor. The app calls it with supabase.rpc('delete_account').
-- It takes no input: it can only ever delete the account that is signed in.
create or replace function public.delete_account()
returns void
language sql
security definer
set search_path = ''
as $$
  delete from auth.users where id = (select auth.uid());
$$;

revoke execute on function public.delete_account() from public, anon;
grant execute on function public.delete_account() to authenticated;
