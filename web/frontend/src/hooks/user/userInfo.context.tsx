import { createContext, useContext } from "react";
import type { UserState, Dispatch } from "./useUserInfo.reducer";

export const UserContext = createContext<
    { state: UserState; dispatch: Dispatch } | undefined
>(undefined);
// exporting context
export const useUser = () => {
    const context = useContext(UserContext);
    if (context === undefined) {
        throw new Error("useUser must be used within a UserContextProvider");
    }
    return context;
};

UserContext.displayName = "UserContext";
