import { OAuth2Client } from 'google-auth-library';
import { AccountError } from './types.js';
import { OAuthCallbackServer } from './callback-server.js';
import logger from '../../utils/logger.js';

// Add mock mode for testing without OAuth
const MOCK_MODE = process.env.MOCK_MODE === 'true';

export class GoogleOAuthClient {
  private oauth2Client: OAuth2Client;
  private callbackServer: OAuthCallbackServer;
  private isMock: boolean;

  constructor() {
    this.isMock = MOCK_MODE;
    const clientId = process.env.GOOGLE_CLIENT_ID;
    const clientSecret = process.env.GOOGLE_CLIENT_SECRET;
    
    if (this.isMock) {
      logger.info('Running in MOCK MODE - OAuth credentials not required');
      this.callbackServer = OAuthCallbackServer.getInstance();
      // Create a mock OAuth2Client
      this.oauth2Client = new OAuth2Client(
        'mock-client-id',
        'mock-client-secret',
        this.callbackServer.getCallbackUrl()
      );
      logger.info('Mock OAuth client initialized successfully');
      return;
    }
    
    if (!clientId || !clientSecret) {
      throw new AccountError(
        'Missing OAuth credentials',
        'AUTH_CONFIG_ERROR',
        'GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET must be provided'
      );
    }

    this.callbackServer = OAuthCallbackServer.getInstance();
    
    logger.info('Initializing OAuth client...');
    this.oauth2Client = new OAuth2Client(
      clientId,
      clientSecret,
      this.callbackServer.getCallbackUrl() // Use localhost:8080 instead of OOB
    );
    logger.info('OAuth client initialized successfully');
    
    // Ensure the callback server is running
    this.callbackServer.ensureServerRunning().catch(error => {
      logger.error('Failed to start OAuth callback server:', error);
    });
  }

  getAuthClient(): OAuth2Client {
    return this.oauth2Client;
  }

  /**
   * Generates the OAuth authorization URL
   * IMPORTANT: When using the generated URL, always use it exactly as returned.
   * Do not attempt to modify, reformat, or reconstruct the URL as this can break
   * the authentication flow. The URL contains carefully encoded parameters that
   * must be preserved exactly as provided.
   */
  async generateAuthUrl(scopes: string[]): Promise<string> {
    if (this.isMock) {
      logger.info('Mock mode: returning mock authorization URL');
      return 'https://mock-oauth-url.example.com/auth';
    }
    
    logger.info('Generating OAuth authorization URL');
    const url = this.oauth2Client.generateAuthUrl({
      access_type: 'offline',
      scope: scopes,
      prompt: 'consent'
    });
    logger.debug('Authorization URL generated successfully');
    return url;
  }

  async waitForAuthorizationCode(): Promise<string> {
    if (this.isMock) {
      logger.info('Mock mode: returning mock authorization code');
      return 'mock-authorization-code';
    }
    
    logger.info('Starting OAuth callback server and waiting for authorization...');
    return await this.callbackServer.waitForAuthorizationCode();
  }

  async getTokenFromCode(code: string): Promise<any> {
    if (this.isMock) {
      logger.info('Mock mode: returning mock tokens');
      return {
        access_token: 'mock-access-token',
        refresh_token: 'mock-refresh-token',
        expiry_date: new Date(Date.now() + 3600 * 1000).getTime()
      };
    }
    
    logger.info('Exchanging authorization code for tokens');
    try {
      const { tokens } = await this.oauth2Client.getToken(code);
      logger.info('Successfully obtained tokens from auth code');
      return tokens;
    } catch (error) {
      throw new AccountError(
        'Failed to exchange authorization code for tokens',
        'AUTH_CODE_ERROR',
        'Please ensure the authorization code is valid and not expired'
      );
    }
  }

  async refreshToken(refreshToken: string): Promise<any> {
    if (this.isMock) {
      logger.info('Mock mode: returning refreshed mock tokens');
      return {
        access_token: 'mock-refreshed-access-token',
        expiry_date: new Date(Date.now() + 3600 * 1000).getTime()
      };
    }
    
    logger.info('Refreshing access token');
    try {
      this.oauth2Client.setCredentials({
        refresh_token: refreshToken
      });
      const { credentials } = await this.oauth2Client!.refreshAccessToken();
      logger.info('Successfully refreshed access token');
      return credentials;
    } catch (error) {
      throw new AccountError(
        'Failed to refresh token',
        'TOKEN_REFRESH_ERROR',
        'Please re-authenticate the account'
      );
    }
  }
}