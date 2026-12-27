import { createContext, useContext } from "react";

interface AuthContextProps {
    token: string | null;
    role: string | null;
    refreshToken: string | null;
    refresh: boolean | null;
    userPhoto: string | null;
    login: (token: string | null, nav?: boolean, lastPath?: string) => void;
    logout: (href: boolean) => void;
    getRole: (role: string) => void;
    getUserPhoto: () => void;
    loginRefresh: (token: string | null) => void;
    setRefresh: (refresh: boolean | null) => void;
    setRefreshToken: (token: string | null) => void;
    setUserPhoto: (photo: string | null) => void;
}

export const AuthContext = createContext<AuthContextProps>({
    token: null,
    role: null,
    refresh: null,
    refreshToken: null,
    userPhoto: null,
    login: () => {},
    logout: () => {},
    getRole: () => {},
    loginRefresh: () => {},
    getUserPhoto: () => {},
    setRefresh: () => {},
    setRefreshToken: () => {},
    setUserPhoto: () => {},
});

export const useAuth = () => {
    const context = useContext(AuthContext);
    if (!context) {
        throw new Error("useAuth must be used within an AuthProvider");
    }
    return context;
};
