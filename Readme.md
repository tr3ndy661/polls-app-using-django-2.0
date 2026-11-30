# Django Polls App 2.0

## This app was made using Django framework and uses Vinted's design system.

- I made the original app from Django's docs for those who are interested, their docs have a tut to learn the frmaework.

- This is an updated version with:
  - custom auth.
  - Registration.
  - Login
  - Deleting/Editing pages for those who **own the Polls only**.

### The older version was the basic app this has simple upgrades and a better UI. User can now upload there own polls instead of using the admin panel, as well as guest users can now browse but cannot vote until they login.

#### This was a fun weekend project and nothing special, maybe I'll add some AI feature to leverage local models for now, in the future we can implement external models as well. (maybe).

### User flow

1. **Create an account**

   ![Account creation page](screenshots/Screenshot%20From%202026-11-27%2018-14-48.png)

2. **Log in**

   ![Login page](screenshots/Screenshot%20From%202026-11-27%2018-14-39.png)

3. **Browse polls and start creating one**

   ![Poll list with the Ask a question button](screenshots/Screenshot%20From%202026-11-27%2018-14-32.png)

4. **Browse a poll as a guest**

   ![Guest poll page prompting the user to log in to vote](screenshots/Screenshot%20From%202026-11-27%2018-15-06.png)

5. **Vote in a poll**

   ![Poll page with voting choices](screenshots/Screenshot%20From%202026-11-27%2018-15-25.png)

6. **View poll results**

   ![Poll results with vote percentages](screenshots/Screenshot%20From%202026-11-27%2018-15-40.png)

7. **Manage polls you own**

   ![Poll page with edit and delete controls](screenshots/Screenshot%20From%202026-11-27%2018-16-30.png)

   ![Poll list with edit and delete controls](screenshots/Screenshot%20From%202026-11-27%2018-16-42.png)

8. **Edit a poll**

   ![Edit poll form](screenshots/Screenshot%20From%202026-11-27%2018-16-54.png)


   ---------------------------------------------------

   ## One feature left to do which is the AI stuff - I'll implment the ai to suggest responses on the mini CRM and polish requests for users of course i'll make it locally ran lol - I guess 1.5B models would be sufficient for my usecase laptop is not the best so we have to improvise lol.
