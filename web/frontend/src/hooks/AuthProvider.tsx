import { useCallback, ReactNode, useEffect, useMemo, useState } from "react";

import { Navigate } from "react-router-dom";

import { useLocalStorage } from "@hooks/useLocalStorage";
import useApi from "@hooks/useApi";

import { jwtDeserializer } from "@utils";
import { getUserPhotoService } from "@services";

import { AuthContext } from "./useAuth";

interface AuthProviderProps {
    children: ReactNode;
}

export const AuthProvider = ({ children }: AuthProviderProps) => {
    const [token, setToken] = useLocalStorage("gpsToken", null);
    const [refreshToken, setRefreshToken] = useLocalStorage("gpsRefresh", null);
    const [role, setRole] = useLocalStorage("gpsRole", null);

    const [userPhoto, setUserPhoto] = useState<string | null>(null);

    const [refresh, setRefresh] = useState<boolean | null>(null);

    const login = useCallback(
        (token: string | null, nav?: boolean) => {
            if (token) {
                setToken(token);
                setRefresh(null);
                <Navigate to="/" replace />;
            }
            if (token && nav) {
                setToken(token);
                setRefresh(null);
                window.history.back();
                // navigate(lastPath);
            }
        },
        [setToken],
    );

    const loginRefresh = useCallback(
        (token: string | null) => {
            if (token) {
                setRefreshToken(token);
            }
        },
        [setRefreshToken],
    );

    const logout = useCallback(
        (href: boolean) => {
            setToken(null);
            setRefreshToken(null);
            setRefresh(null);
            setRole(null);
            if (href) <Navigate to="/auth/login" />;
        },
        [setToken, setRefreshToken, setRole],
    );

    const getRole = useCallback(
        (role: string) => {
            setRole(role);
        },
        [setRole],
    );

    const api = useApi(token, logout);

    const getUserPhoto = useCallback(async () => {
        try {
            const token = localStorage.getItem("gpsToken");
            const tokenDeserialized = jwtDeserializer(token as string);
            if (token) {
                const res = await getUserPhotoService<any>(
                    api,
                    Number(tokenDeserialized?.user_id),
                );
                if (res.statusCode === 200) {
                    setUserPhoto(res.photo);
                }
            }
        } catch (err) {
            console.error(err);
        }
    }, [api]);

    useEffect(() => {
        const interval = setInterval(() => {
            const tokenTest = localStorage.getItem("gpsToken");
            const refreshTest = localStorage.getItem("gpsRefresh");
            const tokenDeserialized = jwtDeserializer(tokenTest as string);
            if (tokenDeserialized) {
                getRole(tokenDeserialized.role_id.toString());
                const currentTime = Date.now() / 1000;
                // 1716307200
                // tokenDeserialized.exp
                if (tokenDeserialized.exp < currentTime) {
                    setRefresh(true);
                    setToken(null);

                    // logout(true);
                }
            }
            if (tokenTest === null && refreshTest === null) {
                logout(true);
            }
            if (tokenTest !== null && refreshTest === null) {
                setRefresh(false);
            }
            if (tokenTest === null && refreshTest !== null) {
                setRefresh(true);
            }
        }, 500);

        return () => {
            clearInterval(interval);
        };
    }, [getRole, logout, setToken]);

    useEffect(() => {
        getUserPhoto();
    }, [getUserPhoto]);

    const value = useMemo(
        () => ({
            token,
            role,
            refresh,
            login,
            logout,
            userPhoto,
            refreshToken,
            loginRefresh,
            getRole,
            getUserPhoto,
            setRefresh,
            setRefreshToken,
            setUserPhoto,
        }),
        [
            token,
            role,
            refresh,
            login,
            logout,
            userPhoto,
            refreshToken,
            loginRefresh,
            getRole,
            getUserPhoto,
            setRefreshToken,
        ],
    );

    return (
        <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
    );
};
