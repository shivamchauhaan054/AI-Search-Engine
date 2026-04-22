# Clerk Authentication Setup Guide

## 🚀 Quick Setup Steps

### 1. Get Your Clerk API Keys
1. Go to https://clerk.com and create a free account
2. Create a new application
3. Copy your **Publishable Key** from the dashboard
4. Update the `.env` file:
   ```
   VITE_CLERK_PUBLISHABLE_KEY=pk_test_your_actual_key_here
   ```

### 2. Enable Google OAuth
1. In Clerk Dashboard, go to **User & Authentication → Social Connections**
2. Click on **Google**
3. Toggle **Enable Google**
4. Use Clerk's default OAuth credentials or add your own:
   - Go to Google Cloud Console
   - Create OAuth 2.0 credentials
   - Add authorized redirect URIs from Clerk dashboard
   - Copy Client ID and Secret to Clerk

### 3. Configure Appearance (Optional)
In Clerk Dashboard → **Customization → Appearance**:
- Match your app's dark mode theme
- Customize logo and branding
- Set colors to match your design

### 4. MongoDB Integration

#### Install MongoDB Package
```bash
npm install mongodb
```

#### Create Backend API Endpoint
You'll need a backend server (Express, Next.js API routes, etc.) to handle the MongoDB sync:

**Example with Express:**
```javascript
// server/routes/user.js
const express = require('express');
const router = express.Router();
const { MongoClient } = require('mongodb');

const mongoUri = process.env.MONGODB_URI;
const client = new MongoClient(mongoUri);

router.post('/api/sync-user', async (req, res) => {
  try {
    const { clerkId, email, firstName, lastName, imageUrl } = req.body;
    
    await client.connect();
    const db = client.db('ai-engine');
    const users = db.collection('users');
    
    // Upsert user data
    await users.updateOne(
      { clerkId },
      {
        $set: {
          clerkId,
          email,
          firstName,
          lastName,
          imageUrl,
          updatedAt: new Date()
        },
        $setOnInsert: {
          createdAt: new Date()
        }
      },
      { upsert: true }
    );
    
    res.json({ success: true });
  } catch (error) {
    console.error('MongoDB sync error:', error);
    res.status(500).json({ error: 'Failed to sync user' });
  }
});

module.exports = router;
```

#### Alternative: Use Clerk Webhooks (Recommended)
1. In Clerk Dashboard → **Webhooks**
2. Create endpoint: `https://your-domain.com/api/webhooks/clerk`
3. Select events: `user.created`, `user.updated`
4. Copy signing secret

**Webhook Handler Example:**
```javascript
const { Webhook } = require('svix');

router.post('/api/webhooks/clerk', async (req, res) => {
  const webhookSecret = process.env.CLERK_WEBHOOK_SECRET;
  const svix_id = req.headers['svix-id'];
  const svix_timestamp = req.headers['svix-timestamp'];
  const svix_signature = req.headers['svix-signature'];
  
  const wh = new Webhook(webhookSecret);
  let event;
  
  try {
    event = wh.verify(JSON.stringify(req.body), {
      'svix-id': svix_id,
      'svix-timestamp': svix_timestamp,
      'svix-signature': svix_signature,
    });
  } catch (err) {
    return res.status(400).json({ error: 'Invalid signature' });
  }
  
  const { id, email_addresses, first_name, last_name, image_url } = event.data;
  
  if (event.type === 'user.created' || event.type === 'user.updated') {
    await client.connect();
    const db = client.db('ai-engine');
    const users = db.collection('users');
    
    await users.updateOne(
      { clerkId: id },
      {
        $set: {
          clerkId: id,
          email: email_addresses[0]?.email_address,
          firstName: first_name,
          lastName: last_name,
          imageUrl: image_url,
          updatedAt: new Date()
        },
        $setOnInsert: {
          createdAt: new Date()
        }
      },
      { upsert: true }
    );
  }
  
  res.json({ success: true });
});
```

### 5. Environment Variables
Create a `.env` file with:
```
VITE_CLERK_PUBLISHABLE_KEY=pk_test_xxxxx
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/ai-engine
CLERK_WEBHOOK_SECRET=whsec_xxxxx
```

## 🎨 How It Works

1. **User visits app** → Clerk checks authentication
2. **Not signed in** → Redirects to Clerk sign-in page
3. **Signs in/up with Google** → Clerk handles OAuth flow
4. **Success** → User data synced to MongoDB
5. **Redirected to dashboard** → Full app access

## 🔐 Features Enabled

✅ Email/Password authentication
✅ Google OAuth (one-click sign-in)
✅ User profile management
✅ Session management
✅ Sign out functionality
✅ User data stored in MongoDB
✅ Dark mode support in auth pages

## 📱 User Experience

- First visit: Sign up page with Google OAuth button
- Existing users: Sign in page
- After auth: Instant dashboard access
- Header shows user info and sign-out button

## 🛠️ Customization

### Change Sign-In/Sign-Up Routes
In `App.jsx`, update ClerkProvider:
```javascript
<ClerkProvider 
  publishableKey={clerkPubKey}
  signInUrl="/login"
  signUpUrl="/register"
>
```

### Add More OAuth Providers
Clerk Dashboard → Social Connections:
- Facebook
- GitHub
- Microsoft
- Discord
- Twitter/X

### Customize User Button
In `Header.jsx`:
```javascript
<UserButton 
  appearance={{
    elements: {
      avatarBox: "w-10 h-10 ring-2 ring-blue-500",
      userButtonPopoverCard: "shadow-xl"
    }
  }}
  showName={true}
/>
```

## 🚨 Important Notes

1. **Publishable Key**: Safe to use in frontend code
2. **Secret Key**: NEVER expose in frontend (use only in backend)
3. **Webhooks**: Preferred method for MongoDB sync (more reliable than client-side)
4. **CORS**: Configure your backend to allow requests from your frontend domain
5. **MongoDB Atlas**: Use IP whitelist or allow all IPs (0.0.0.0/0) for development

## 📊 MongoDB User Schema

```javascript
{
  _id: ObjectId,
  clerkId: "user_xxxxx",
  email: "user@example.com",
  firstName: "John",
  lastName: "Doe",
  imageUrl: "https://img.clerk.com/...",
  createdAt: ISODate("2024-01-15T10:30:00Z"),
  updatedAt: ISODate("2024-01-15T10:30:00Z")
}
```

## 🎯 Testing

1. Clear browser cache and cookies
2. Visit your app
3. You should be redirected to Clerk sign-in
4. Click "Sign in with Google"
5. Complete OAuth flow
6. You should land on dashboard
7. Check MongoDB to verify user document was created

## 🆘 Troubleshooting

**Can't see sign-in page?**
- Check if VITE_CLERK_PUBLISHABLE_KEY is set correctly
- Restart dev server after changing .env

**Google OAuth not working?**
- Verify Google is enabled in Clerk dashboard
- Check authorized redirect URIs

**MongoDB sync failing?**
- Verify MongoDB connection string
- Check backend server is running
- Ensure CORS is configured
- Check network tab for API errors

**Dark mode not working in Clerk components?**
- Add `appearance` prop to ClerkProvider with custom theme
