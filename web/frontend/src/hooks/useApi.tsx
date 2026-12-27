import { useMemo } from "react";
import axios, { AxiosError, AxiosInstance } from "axios";
import { useUser } from "@hooks";

export default function useApi(
    token: string | null,
    logout: (href: boolean) => void,
): AxiosInstance {
    const { dispatch: userDispatch } = useUser();
    return useMemo(
        () => createApi(token, logout, userDispatch),
        [token, logout, userDispatch],
    );
}

function createApi(
    token: string | null,
    logout: (href: boolean) => void,
    userDispatch: ReturnType<typeof useUser>["dispatch"],
): AxiosInstance {
    const axiosInstance = axios.create({
        baseURL: import.meta.env.VITE_API_URL,
        headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token ?? ""}`,
        },
    });

    axiosInstance.interceptors.response.use(
        (response) => {
            if (response.status === 200) {
                response.data.statusCode = response.status;
            }
            if (response.status === 201) {
                response.data.statusCode = response.status;
            }
            if (response.status === 204) {
                response.data = {
                    msg: "Deleted Succesfully",
                    response: "",
                    status: "success",
                    statusCode: response.status,
                };
            }
            return response;
        },

        (error: AxiosError) => {
            const status = error.response ? error.response.status : null;
            if (error && status === 401) {
                logout(false);
            }
            if (error && status === 403 && error.config) {
                userDispatch({
                    type: "INIT",
                    method: error.config.method ?? "",
                });
                setTimeout(() => {
                    userDispatch({
                        type: "UNAUTHORIZE",
                        method: error.config ? (error.config.method ?? "") : "",
                    });
                }, 50);
            }
            const requestResponse: XMLHttpRequest = error.request;
            return {
                data: {
                    msg: error.message,
                    response: error.response?.data,
                    status: "error",
                    statusCode: requestResponse.status,
                },
            };
        },
    );

    return axiosInstance;
}
