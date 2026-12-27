import { RouterProvider } from "react-router-dom";
import { router } from "./routes/browserRouter";
import { AuthProvider } from "@hooks/AuthProvider";
import { UserContextProvider } from "@hooks/user/UserContextProvider";

function App() {
    return (
        <UserContextProvider>
            <AuthProvider>
                <RouterProvider router={router} />
            </AuthProvider>
        </UserContextProvider>
    );
}

export default App;
