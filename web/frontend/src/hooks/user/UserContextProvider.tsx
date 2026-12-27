import React, { useReducer } from "react";
import { initialState, useUserInfo } from "./useUserInfo.reducer";
import { UserContext } from "./userInfo.context";

type UserContextType = {
    children: React.ReactNode;
};

export const UserContextProvider = ({ children }: UserContextType) => {
    const [state, dispatch] = useReducer(useUserInfo, initialState);
    const value = { state, dispatch };
    return (
        <UserContext.Provider value={value}>{children}</UserContext.Provider>
    );
};
