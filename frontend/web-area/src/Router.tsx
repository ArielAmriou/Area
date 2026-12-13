import { BrowserRouter, Routes, Route } from "react-router";
import App from "./pages/status/App";
import Home from "./pages/home/Home";
import NewAutomation from "./pages/automations/NewAutomation";
import EditAutomation from "./pages/automations/EditAutomation";
import Login from "./pages/auth/Login";
import Register from "./pages/auth/Register";
import Services from "./pages/services/Services";
import Profile from "./pages/profile/Profile";

const routes: { [route: string] : React.JSX.Element; } = {
    "/": <Home/>,
    "/status": <App/>,
    "/login": <Login/>,
    "/register": <Register/>,
    "/services": <Services/>,
    "/automations/new": <NewAutomation/>,
    "/automations/:id/edit": <EditAutomation/>,
    "/profile": <Profile/>
};

function Router() {
    return (
        <BrowserRouter>
            <Routes>
                {Object.entries(routes).map(([route, jsx]) => (
                    <Route key={route} path={route} element={jsx} />
                ))}
            </Routes>
        </BrowserRouter>
    );
}

export default Router